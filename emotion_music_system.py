import cv2
import numpy as np
import os
import base64
import requests
import json
import webbrowser
import sys  # Import sys module
from tkinter import *
from tkinter import filedialog, messagebox, ttk
from keras.preprocessing.image import img_to_array
from keras.models import load_model
from playsound import playsound

# Load face detection and emotion classification models
detection_model_path = 'haarcascade_frontalface_default.xml'
emotion_model_path = '_mini_XCEPTION.106-0.65.hdf5'
face_detection = cv2.CascadeClassifier(detection_model_path)
emotion_classifier = load_model(emotion_model_path, compile=False)

# Define emotion labels
EMOTIONS = ["angry", "disgust", "scared", "happy", "sad", "surprised", "neutral"]

# Spotify API Credentials
CLIENT_ID = 'b1db2ffaca54ddab1157e08f48e1aca'  # Replace with your Spotify Client ID
CLIENT_SECRET = '63641f0c7814aec85679e7227629c79'  # Replace with your Spotify Client Secret

# Function to get access token from Spotify API
def get_spotify_access_token():
    auth_url = 'https://accounts.spotify.com/api/token'
    headers = {
        'Authorization': 'Basic ' + base64.b64encode(f'{CLIENT_ID}:{CLIENT_SECRET}'.encode()).decode('utf-8')
    }
    data = {'grant_type': 'client_credentials'}
    response = requests.post(auth_url, headers=headers, data=data)
    access_token = response.json().get('access_token')
    return access_token

# Initialize Tkinter GUI
main = Tk()
main.title("Emotion-Based Music Recommendation System")
main.geometry("800x600")
main.config(bg='brown')

global filename
filename = None  # Store the captured or uploaded image path

# Function to capture live image from webcam
def capture_image():
    global filename
    cap = cv2.VideoCapture(0)  # Open webcam

    while True:
        ret, frame = cap.read()
        if not ret:
            messagebox.showerror("Error", "Failed to capture image")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)  # Convert to grayscale
        faces = face_detection.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)

        # Draw rectangle around detected face
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        cv2.imshow("Press 's' to Capture & Save", frame)

        key = cv2.waitKey(1)
        if key == ord('s'):  # Save image when 's' is pressed
            filename = "captured_face.jpg"
            cv2.imwrite(filename, frame)
            messagebox.showinfo("Success", "Image Captured Successfully!")
            break
        elif key == ord('q'):  # Quit camera
            break

    cap.release()
    cv2.destroyAllWindows()

# Function to upload an image
def upload_image():
    global filename
    filename = filedialog.askopenfilename(filetypes=[("Image Files", "*.jpg;*.jpeg;*.png")])
    
    if filename:
        messagebox.showinfo("Success", "Image Uploaded Successfully!")

# Function to detect emotion from an image
def detect_emotion():
    global filename

    if not filename:
        messagebox.showerror("Error", "No image found. Please upload or capture an image.")
        return

    frame = cv2.imread(filename, 0)  # Read image in grayscale
    faces = face_detection.detectMultiScale(frame, scaleFactor=1.3, minNeighbors=5)

    if len(faces) == 0:
        messagebox.showinfo("Result", "No face detected!")
        return

    (x, y, w, h) = faces[0]  # Get first detected face
    roi = frame[y:y + h, x:x + w]  # Extract face region
    roi = cv2.resize(roi, (48, 48))  # Resize to match model input
    roi = roi.astype("float") / 255.0  # Normalize pixel values
    roi = img_to_array(roi)
    roi = np.expand_dims(roi, axis=0)

    preds = emotion_classifier.predict(roi)[0]
    label = EMOTIONS[preds.argmax()]  # Get predicted emotion
    emotion_label.config(text=f"Detected Emotion: {label}")  # Update emotion label

    # Recommend songs based on emotion
    recommend_songs(label)

# Function to recommend and play songs based on emotion
def recommend_songs(emotion):
    global songslist, value
    value.clear()

    # Get Spotify Access Token
    access_token = get_spotify_access_token()
    if access_token:
        # Spotify API search for tracks based on emotion
        search_url = f'https://api.spotify.com/v1/search?q={emotion}&type=track&limit=10'
        headers = {'Authorization': f'Bearer {access_token}'}
        response = requests.get(search_url, headers=headers)
        if response.status_code == 200:
            tracks = response.json().get('tracks', {}).get('items', [])
            for track in tracks:
                value.append(track['name'])  # Add track name to the value list

    # Search for local songs based on emotion
    path = 'songs'  # Folder where songs are stored
    for root, dirs, files in os.walk(path):
        for file in files:
            if emotion in file.lower():
                value.append(file)

    if not value:
        messagebox.showinfo("No Songs", f"No songs found for emotion: {emotion}")

    songslist['values'] = value  # Update combobox with recommended songs

# Function to play selected song (either from Spotify or local file)
def play_song():
    song_name = songslist.get()
    if song_name:
        # Check if song is from local files or Spotify
        if os.path.exists(f'songs/{song_name}'):  # Local song
            playsound(f'songs/{song_name}')
        else:  # Spotify song
            search_url = f'https://api.spotify.com/v1/search?q={song_name}&type=track&limit=1'
            headers = {'Authorization': f'Bearer {get_spotify_access_token()}'}
            response = requests.get(search_url, headers=headers)
            if response.status_code == 200:
                track_url = response.json()['tracks']['items'][0]['external_urls']['spotify']
                # Open Spotify track in the browser
                webbrowser.open(track_url)
            else:
                messagebox.showwarning("Error", "Failed to play the song.")
    else:
        messagebox.showwarning("Warning", "No song selected!")

# Function to exit the application
def exit_function():
    main.quit()  # Stop the Tkinter mainloop
    sys.exit()   # Terminate the Python script

# GUI Design
font1 = ('times', 14, 'bold')

capture_btn = Button(main, text="Capture Image", command=capture_image, font=font1)
capture_btn.place(x=50, y=50)

upload_btn = Button(main, text="Upload Image", command=upload_image, font=font1)
upload_btn.place(x=200, y=50)

detect_btn = Button(main, text="Detect Emotion", command=detect_emotion, font=font1)
detect_btn.place(x=350, y=50)

songslist = ttk.Combobox(main, values=[], font=font1)
songslist.place(x=400, y=100)

play_btn = Button(main, text="Play Song", command=play_song, font=font1)
play_btn.place(x=50, y=150)

value = []  # List to store recommended song names

# Label to display detected emotion
emotion_label = Label(main, text="Detected Emotion: None", font=('times', 14))
emotion_label.place(x=50, y=200)

# Exit button to close the app
exit_btn = Button(main, text="Exit", command=exit_function, font=font1)
exit_btn.place(x=700, y=550)

main.mainloop()
