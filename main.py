import customtkinter as ctk
import threading
import time
import os
import json
import datetime
import re
import requests
from ai_core import AssistantAI
from voice_core import VoiceEngine

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("GabliDPI Sistem Asistanı")
        self.geometry("900x650")
        self.configure(fg_color="#08080A") 
        self.resizable(False, False)
        
        # --- GİZLİ APPDATA KLASÖRÜ AYARI ---
        appdata_path = os.getenv('APPDATA')
        self.asistan_folder = os.path.join(appdata_path, 'SiberAsistan')
        if not os.path.exists(self.asistan_folder):
            os.makedirs(self.asistan_folder)
        
        self.settings_file = os.path.join(self.asistan_folder, 'settings.json')
        
        self.ai = AssistantAI()
        self.voice = VoiceEngine()
        
        self.load_saved_settings()

        self.is_chat_open = False
        self.chat_panel_width = 300
        self.mic_enabled = True
        self.sphere_state = "idle" 
        self.sphere_radius = 80
        self.pulse_direction = 1
        
        self.jarvis_awake = True 
        
        self.lock = threading.Lock()

        self.setup_ui()
        self.animate_sphere()

    def load_saved_settings(self):
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    device_index = data.get("input_device_index")
                    if device_index is not None:
                        self.voice.set_input_device(device_index)
            except Exception as e:
                print(f"Ayarlar yüklenirken hata: {e}")

    def save_hardware_settings(self, device_index):
        try:
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump({"input_device_index": device_index}, f, indent=4)
        except Exception as e:
            print(f"Ayar kaydetme hatası: {e}")

    def setup_ui(self):
        self.settings_btn = ctk.CTkButton(
            self, text="⚙ Donanım Ayarları", width=140, height=32,
            fg_color="#121216", hover_color="#1A1A22", text_color="#A0A0AA",
            corner_radius=6, font=("Arial", 12, "bold"), command=self.open_settings
        )
        self.settings_btn.place(x=20, y=20)

        self.chat_toggle_btn = ctk.CTkButton(
            self, text="💬 Sohbet Panelini Aç", width=150, height=32,
            fg_color="#121216", hover_color="#1A1A22", text_color="#A0A0AA",
            corner_radius=6, font=("Arial", 12, "bold"), command=self.toggle_chat_panel
        )
        self.chat_toggle_btn.place(x=730, y=20)

        self.canvas = ctk.CTkCanvas(
            self, width=340, height=340, 
            bg="#08080A", highlightthickness=0
        )
        self.canvas.place(x=280, y=130)
        self.canvas.bind("<Button-1>", self.on_sphere_click)

        self.control_frame = ctk.CTkFrame(self, width=320, height=60, fg_color="#0F0F12", corner_radius=10)
        self.control_frame.place(x=290, y=490)

        self.mic_btn = ctk.CTkButton(
            self.control_frame, text="🎤 Mikrofon: Açık", width=110, height=38,
            fg_color="#16161A", hover_color="#222226", text_color="#ECECED",
            font=("Arial", 11, "bold"), command=self.toggle_mic
        )
        self.mic_btn.pack(side="left", expand=True, padx=8)

        self.vol_down_btn = ctk.CTkButton(
            self.control_frame, text="🔉 Kıs", width=65, height=38,
            fg_color="#16161A", hover_color="#222226", text_color="#ECECED",
            font=("Arial", 11, "bold"), command=self.volume_down
        )
        self.vol_down_btn.pack(side="left", expand=True, padx=4)

        self.vol_up_btn = ctk.CTkButton(
            self.control_frame, text="🔊 Aç", width=65, height=38,
            fg_color="#16161A", hover_color="#222226", text_color="#ECECED",
            font=("Arial", 11, "bold"), command=self.volume_up
        )
        self.vol_up_btn.pack(side="left", expand=True, padx=4)

        self.chat_panel = ctk.CTkFrame(self, width=self.chat_panel_width, height=650, fg_color="#0C0C0F", corner_radius=0)
        self.chat_panel.place(x=900, y=0) 

        self.panel_header_frame = ctk.CTkFrame(self.chat_panel, fg_color="transparent", width=280, height=40)
        self.panel_header_frame.pack(fill="x", padx=10, pady=15)

        self.chat_title = ctk.CTkLabel(self.panel_header_frame, text="Sohbet", text_color="#FFFFFF", font=("Arial", 14, "bold"))
        self.chat_title.pack(side="left", padx=5)

        self.close_panel_btn = ctk.CTkButton(
            self.panel_header_frame, text="❌ Kapat", width=65, height=26,
            fg_color="#1C1C24", hover_color="#7F1D1D", text_color="#EF4444",
            font=("Arial", 11, "bold"), corner_radius=5, command=self.toggle_chat_panel
        )
        self.close_panel_btn.pack(side="right", padx=2)

        self.new_chat_btn = ctk.CTkButton(
            self.panel_header_frame, text="✨ Yeni Sohbet", width=95, height=26,
            fg_color="#1E1E24", hover_color="#2A2A35", text_color="#10B981",
            font=("Arial", 11, "bold"), corner_radius=5, command=self.start_new_chat
        )
        self.new_chat_btn.pack(side="right", padx=2)

        self.chat_textbox = ctk.CTkTextbox(self.chat_panel, width=270, height=480, fg_color="#121216", text_color="#E4E4E7", state="disabled", wrap="word")
        self.chat_textbox.pack(padx=15, pady=5)

        self.input_frame = ctk.CTkFrame(self.chat_panel, fg_color="transparent", height=50)
        self.input_frame.pack(fill="x", padx=15, pady=10)

        self.chat_entry = ctk.CTkEntry(self.input_frame, placeholder_text="Mesajınızı yazın...", width=180, fg_color="#121216", text_color="#FFFFFF", border_color="#27272A")
        self.chat_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.chat_entry.bind("<Return>", lambda event: self.send_text_message())

        self.send_btn = ctk.CTkButton(self.input_frame, text="Gönder", width=60, fg_color="#10B981", hover_color="#059669", font=("Arial", 11, "bold"), command=self.send_text_message)
        self.send_btn.pack(side="right")

    def animate_sphere(self):
        self.canvas.delete("all")
        cx, cy = 170, 170

        with self.lock:
            current_awake = self.jarvis_awake

        if not current_awake:
            color = "#1E293B"
            self.sphere_radius = 78
        elif self.sphere_state == "listening":
            color = "#10B981" 
            self.sphere_radius += 0.5 * self.pulse_direction
            if self.sphere_radius > 85 or self.sphere_radius < 75:
                self.pulse_direction *= -1
        elif self.sphere_state == "thinking":
            color = "#0EA5E9" 
            self.sphere_radius = 80 + (time.time() * 10 % 6)
        elif self.sphere_state == "speaking":
            color = "#8B5CF6" 
            if self.voice.is_speaking():
                self.sphere_radius += 1.0 * self.pulse_direction
                if self.sphere_radius > 90 or self.sphere_radius < 76:
                    self.pulse_direction *= -1
            else:
                self.sphere_state = "idle"
        else: 
            color = "#16A34A"
            self.sphere_radius += 0.1 * self.pulse_direction
            if self.sphere_radius > 81 or self.sphere_radius < 79:
                self.pulse_direction *= -1

        self.canvas.create_oval(cx - (self.sphere_radius + 4), cy - (self.sphere_radius + 4),
                                cx + (self.sphere_radius + 4), cy + (self.sphere_radius + 4),
                                fill="", outline="#1E293B", width=2)

        self.canvas.create_oval(cx - self.sphere_radius, cy - self.sphere_radius, 
                                cx + self.sphere_radius, cy + self.sphere_radius, 
                                fill=color, outline="")

        self.after(30, self.animate_sphere)

    def on_sphere_click(self, event):
        if self.sphere_state == "speaking":
            self.voice.stop_speaking()
            self.update_chat("Sistem", "[Söz Kesildi]")
            self.sphere_state = "idle"

    def toggle_chat_panel(self):
        if not self.is_chat_open:
            self.chat_toggle_btn.configure(text="💬 Sohbeti Gizle")
            self.is_chat_open = True
            self.animate_chat(900, 600, -30) 
        else:
            self.chat_toggle_btn.configure(text="💬 Sohbet Panelini Aç")
            self.is_chat_open = False
            self.animate_chat(600, 900, 30) 

    def animate_chat(self, current_x, target_x, step):
        if (step < 0 and current_x > target_x) or (step > 0 and current_x < target_x):
            next_x = current_x + step
            if (step < 0 and next_x < target_x) or (step > 0 and next_x > target_x):
                next_x = target_x
            
            self.chat_panel.place(x=next_x, y=0)
            self.after(8, lambda: self.animate_chat(next_x, target_x, step))
        else:
            self.chat_panel.place(x=target_x, y=0)

    def start_new_chat(self):
        self.ai.clear_history()
        self.chat_textbox.configure(state="normal")
        self.chat_textbox.delete("1.0", "end")
        self.chat_textbox.configure(state="disabled")
        self.update_chat("Sistem", "Yeni bir konuya geçildi. Eski hafıza temizlendi.")

    def send_text_message(self):
        text = self.chat_entry.get().strip()
        if text:
            self.chat_entry.delete(0, "end")
            threading.Thread(target=self.process_text_input, args=(text,), daemon=True).start()

    def process_text_input(self, text):
        if self.voice.is_speaking():
            self.voice.stop_speaking()
            
        self.update_chat("Sen", text)
        
        processed = self.check_local_commands(text)
        if processed:
            return

        self.sphere_state = "thinking"
        ai_text = self.ai.get_response(text)
        
        if ai_text and ai_text.strip():
            self.update_chat("Jarvis", ai_text)
            self.sphere_state = "speaking"
            self.voice.speak(ai_text)
        else:
            self.sphere_state = "idle"

    def update_chat(self, sender, message):
        self.chat_textbox.configure(state="normal")
        self.chat_textbox.insert("end", f"{sender}: {message}\n\n")
        self.chat_textbox.configure(state="disabled")
        self.chat_textbox.see("end")

    def open_settings(self):
        settings_win = ctk.CTkToplevel(self)
        settings_win.title("Donanım Ayarları")
        settings_win.geometry("400x300")
        settings_win.configure(fg_color="#121214")
        settings_win.transient(self)
        settings_win.grab_set()

        lbl = ctk.CTkLabel(settings_win, text="Giriş Aygıtı (Mikrofon) Seçimi:", text_color="#FFFFFF")
        lbl.pack(pady=20)

        devices = self.voice.get_audio_devices()
        display_devices = ["Sistem Varsayılanı (Aktif Mikrofon)"] + devices

        current_selection = "Sistem Varsayılanı (Aktif Mikrofon)"
        if self.voice.input_device_index is not None and self.voice.input_device_index < len(devices):
            current_selection = devices[self.voice.input_device_index]

        device_combo = ctk.CTkComboBox(settings_win, values=display_devices, width=300, fg_color="#1A1A1E")
        device_combo.set(current_selection)
        device_combo.pack(pady=10)

        def save_settings():
            selection = device_combo.get()
            if selection == "Sistem Varsayılanı (Aktif Mikrofon)":
                self.voice.set_input_device(None)
                self.save_hardware_settings(None)
            else:
                if selection in devices:
                    idx = devices.index(selection)
                    self.voice.set_input_device(idx)
                    self.save_hardware_settings(idx)
            settings_win.destroy()

        save_btn = ctk.CTkButton(settings_win, text="Kaydet", fg_color="#10B981", command=save_settings)
        save_btn.pack(pady=30)

    def toggle_mic(self):
        self.mic_enabled = not self.mic_enabled
        if self.mic_enabled:
            self.mic_btn.configure(text="🎤 Mikrofon: Açık", fg_color="#16161A")
        else:
            self.mic_btn.configure(text="🔇 Mikrofon: Kapalı", fg_color="#7F1D1D")
            self.sphere_state = "idle"

    def volume_up(self):
        import pygame
        if pygame.mixer.get_init():
            curr = pygame.mixer.music.get_volume()
            pygame.mixer.music.set_volume(min(1.0, curr + 0.1))

    def volume_down(self):
        import pygame
        if pygame.mixer.get_init():
            curr = pygame.mixer.music.get_volume()
            pygame.mixer.music.set_volume(max(0.0, curr - 0.1))

    def start_timer_thread(self, amount, unit="dakika"):
        def timer_target():
            sleep_time = amount if unit == "saniye" else amount * 60
            time.sleep(sleep_time)
            
            unit_str = "Saniye" if unit == "saniye" else "Dakika"
            self.update_chat("Sistem", f"⏱ Zamanlayıcı Süresi Doldu! ({amount} {unit_str})")
            self.voice.play_timer_alarm()
            
            self.sphere_state = "speaking"
            self.voice.speak(f"Süre bitti kanka! {amount} {unit}'lik zamanlayıcı tamamlandı.")
        
        threading.Thread(target=timer_target, daemon=True).start()

    def check_local_commands(self, text):
        raw_text = text.lower().strip()

        if "saat kaç" in raw_text or "saati söyle" in raw_text:
            simdi = datetime.datetime.now()
            saat_str = simdi.strftime("%H:%M")
            cevap = f"Şu an saat {saat_str} kanka."
            self.update_chat("Jarvis", cevap)
            self.sphere_state = "speaking"
            self.voice.speak(cevap)
            return True

        if "zamanlayıcı" in raw_text or "timer" in raw_text or "sayaç" in raw_text:
            rakamlar = re.findall(r'\d+', raw_text)
            if rakamlar:
                sure = int(rakamlar[0])
                if "saniye" in raw_text or "sn" in raw_text:
                    birim = "saniye"
                else:
                    birim = "dakika"
                
                cevap = f"{sure} {birim}lik zamanlayıcıyı arka planda başlattım kanka. Süre bitince haber vereceğim."
                self.update_chat("Jarvis", cevap)
                self.sphere_state = "speaking"
                self.voice.speak(cevap)
                self.start_timer_thread(sure, birim)
                return True

        if "hava durumu" in raw_text or "hava nasıl" in raw_text:
            self.update_chat("Sistem", "Hava durumu verileri çekiliyor...")
            try:
                url = "https://api.open-meteo.com/v1/forecast?latitude=41.0082&longitude=28.9784&current_weather=true"
                response = requests.get(url, timeout=5).json()
                if "current_weather" in response:
                    weather = response["current_weather"]
                    derece = round(weather["temperature"])
                    ruzgar = round(weather["windspeed"])
                    cevap = f"Şu an İstanbul'da hava yaklaşık {derece} derece kanka. Rüzgar hızı ise saatte {ruzgar} kilometre civarında."
                    self.update_chat("Jarvis", cevap)
                    self.sphere_state = "speaking"
                    self.voice.speak(cevap)
                else:
                    raise Exception("Veri alınamadı.")
            except Exception as e:
                cevap = "Hava durumu verilerini internetten çekemedim kanka, bağlantını bir kontrol et istersen."
                self.update_chat("Jarvis", cevap)
                self.sphere_state = "speaking"
                self.voice.speak(cevap)
            return True

        return False

    def assistant_loop(self):
        """Kırılmaz (Crash-Proof) Asistan Döngüsü - Hata yapsa bile çökmeyi engeller."""
        while True:
            # EN ÖNEMLİ KISIM: Tüm döngüyü try-except içine aldık ki çökmesin!
            try:
                # 1. Jarvis Konuşuyorsa Bekle
                if self.voice.is_speaking():
                    self.sphere_state = "speaking"
                    time.sleep(0.05)
                    continue

                # 2. Konuşma Bittikten Hemen Sonraki Yankı Payı
                if self.sphere_state == "speaking":
                    self.sphere_state = "idle"
                    time.sleep(0.2) # Yankıyı yutması için yeterli bir süre
                    continue

                # 3. Mikrofon Dinleme Aşaması
                if self.mic_enabled and self.sphere_state == "idle":
                    
                    with self.lock:
                        is_awake = self.jarvis_awake
                    
                    if is_awake:
                        self.sphere_state = "listening"
                    
                    # DİKKAT: listen fonksiyonu hata verirse sistem çökmesin diye burada koruma var
                    try:
                        user_text = self.voice.listen()
                    except Exception as e:
                        print(f"[HATA] Mikrofon dinlemesi başarısız oldu: {e}")
                        user_text = ""
                        time.sleep(0.5)
                        
                    # Eğer dinlemeden boş değer dönerse döngüyü başa sar
                    if not user_text or user_text.strip() == "":
                        self.sphere_state = "idle"
                        continue

                    # Jarvis konuşmaya başladıysa veya mikrofon kapandıysa iptal
                    if self.voice.is_speaking() or not self.mic_enabled:
                        continue

                    cleaned_input = user_text.strip().lower()

                    if len(cleaned_input) > 1:
                        
                        if not is_awake:
                            if "jarvis" in cleaned_input:
                                with self.lock:
                                    self.jarvis_awake = True
                                self.voice.play_wake_sound()
                                self.update_chat("Sistem", "Jarvis: Dinliyorum...")
                                self.sphere_state = "speaking"
                                self.voice.speak("Dinliyorum kanka, buradayım.")
                        else:
                            if "uyu" in cleaned_input or "uyku moduna geç" in cleaned_input:
                                with self.lock:
                                    self.jarvis_awake = False
                                self.voice.play_sleep_sound()
                                self.update_chat("Jarvis", "Anlaşıldı, ben uyku moduna geçiyorum.")
                                self.sphere_state = "speaking"
                                self.voice.speak("Anlaşıldı, ben uyku moduna geçiyorum.")
                            else:
                                self.update_chat("Sen", user_text)
                                processed = self.check_local_commands(user_text)
                                
                                if not processed:
                                    self.sphere_state = "thinking"
                                    try:
                                        ai_text = self.ai.get_response(user_text)
                                        if ai_text and ai_text.strip():
                                            self.update_chat("Jarvis", ai_text)
                                            self.sphere_state = "speaking"
                                            self.voice.speak(ai_text)
                                        else:
                                            self.sphere_state = "idle"
                                    except Exception as e:
                                        print(f"[HATA] AI cevap üretemedi: {e}")
                                        self.sphere_state = "idle"
                
                time.sleep(0.05)
                
            except Exception as critical_error:
                # EĞER DÖNGÜ TAMAMEN PATLARSA BİLE ÇÖKMESİN DİYE BURADA YAKALIYORUZ
                print(f"[KRİTİK HATA] Asistan döngüsü kurtarıldı: {critical_error}")
                self.sphere_state = "idle"
                time.sleep(1)

if __name__ == "__main__":
    app = App()
    t = threading.Thread(target=app.assistant_loop, daemon=True)
    t.start()
    app.mainloop()