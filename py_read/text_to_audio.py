from gtts import gTTS
import pygame
import io
import time
import sum_reader_word as sum_reader
# import sum_reader as sum_reader
# Start prediction module
sum_reader.start()

pygame.mixer.init()

def speak(text):
    if not text or not text.strip():
        return

    tts = gTTS(text, lang="fr")
    mp3_data = io.BytesIO()
    tts.write_to_fp(mp3_data)
    mp3_data.seek(0)

    pygame.mixer.music.load(mp3_data)
    pygame.mixer.music.play()

    while pygame.mixer.music.get_busy():
        time.sleep(0.01)


print("Listening for words...\n")

last_spoken = None

while True:
    word = sum_reader.total

    if word is not None and word != last_spoken:
        print("Speaking:", word)
        speak(word)
        last_spoken = word

    time.sleep(0.05)
