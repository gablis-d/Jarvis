import speech_recognition as sr
import edge_tts
import pygame
import os
import asyncio
import json
import re
import winsound  # Estetik ses efektleri için yerleşik kütüphane

class VoiceEngine:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        
        # GÜRÜLTÜ FİLTRE AYARLARI
        self.recognizer.dynamic_energy_threshold = False 
        self.recognizer.energy_threshold = 1100  # Jarvis için hassasiyeti hafif artırdık          
        self.recognizer.pause_threshold = 0.8            
        
        self.input_device_index = None
        
        # --- GİZLİ APPDATA KLASÖRÜ ENTEGRASYONU ---
        appdata_path = os.getenv('APPDATA')
        self.asistan_folder = os.path.join(appdata_path, 'SiberAsistan')
        
        if not os.path.exists(self.asistan_folder):
            os.makedirs(self.asistan_folder)
            
        self.config_file = os.path.join(self.asistan_folder, 'settings.json')
        self.temp_audio_file = os.path.join(self.asistan_folder, 'temp_response.mp3')
        
        self.load_settings()
        
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        self._is_speaking = False

    def play_wake_sound(self):
        """Jarvis uyandığında çıkacak estetik siber şıızt/bip efekti"""
        try:
            winsound.Beep(2000, 60)
            winsound.Beep(3000, 40)
        except Exception:
            pass

    def play_sleep_sound(self):
        """Jarvis uykuya daldığında çıkacak kibar sönümleme efekti"""
        try:
            winsound.Beep(1500, 80)
            winsound.Beep(1000, 100)
        except Exception:
            pass

    def play_timer_alarm(self):
        """Zamanlayıcı bittiğinde çalacak zarif piyano tınılı uyarı serisi"""
        try:
            for _ in range(3):
                winsound.Beep(1046, 150) # C6 Notası
                winsound.Beep(1318, 150) # E6 Notası
                winsound.Beep(1568, 200) # G6 Notası
        except Exception:
            pass

    def get_audio_devices(self):
        try:
            return sr.Microphone.list_microphone_names()
        except Exception:
            return []

    def set_input_device(self, index):
        self.input_device_index = index
        self.save_settings()

    def save_settings(self):
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump({"mic_index": self.input_device_index}, f)
        except Exception:
            pass

    def load_settings(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.input_device_index = data.get("mic_index", None)
            except Exception:
                self.input_device_index = None

    def listen(self):
        try:
            with sr.Microphone(device_index=self.input_device_index) as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
                try:
                    # Süre limitlerini Jarvis'in rahat yakalaması için esnettik
                    audio = self.recognizer.listen(source, timeout=4, phrase_time_limit=10)
                    text = self.recognizer.recognize_google(audio, language="tr-TR")
                    return text
                except Exception:
                    return ""
        except Exception:
            return ""

    async def _generate_speech(self, text):
        clean_text = re.sub(r'[^\w\s,.?!\'\";:üÜğĞıİşŞçÇöÖ]', '', text)
        clean_text = " ".join(clean_text.split())
        
        communicate = edge_tts.Communicate(clean_text, "tr-TR-AhmetNeural", rate="+18%", pitch="+0Hz")
        await communicate.save(self.temp_audio_file)

    def speak(self, text):
        self.stop_speaking() 
        self._is_speaking = True
        
        asyncio.run(self._generate_speech(text))
        
        if os.path.exists(self.temp_audio_file):
            try:
                pygame.mixer.music.load(self.temp_audio_file)
                pygame.mixer.music.play()
            except Exception:
                self._is_speaking = False

    def stop_speaking(self):
        self._is_speaking = False
        try:
            if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                pygame.mixer.music.stop()
            pygame.mixer.music.unload() 
            
            if os.path.exists(self.temp_audio_file):
                os.remove(self.temp_audio_file)
        except Exception:
            pass

    def is_speaking(self):
        if pygame.mixer.get_init():
            if pygame.mixer.music.get_busy():
                return True
            else:
                if self._is_speaking:
                    self.stop_speaking()
        return False