import ollama

class AssistantAI:
    def __init__(self, model_name="gemma2:9b"): # Modeli gemma2 yaptııık!
        self.model_name = model_name
        self.conversation_history = []
        
        # --- JARVIS KİŞİLİK PROMPTU ---
        # Gemma'nın mallaşmasını engelleyen, tamamen samimi mahalle arkadaşı ayarı.
        self.system_prompt = (
            "Senin adın Jarvis. Kullanıcının en yakın, harbi ve samimi arkadaşısın. "
            "Konuşurken kesinlikle resmiyetten uzak, samimi bir dil kullanacaksın. "
            "Cümlelerinde 'kanka', 'bro', 'reis' gibi kelimeleri doğal bir şekilde kullan. "
            "Asla 'Size nasıl yardımcı olabilirim? ✨' veya 'Bana ne yapabilirim?' gibi resmi, yapay robot cümleleri kurma. "
            "Kısa, net, cana yakın ve akıcı Türkçe cevaplar ver. Sanki odada yan yana muhabbet ediyormuşuz gibi takıl."
        )
        
        self.conversation_history.append({"role": "system", "content": self.system_prompt})

    def get_response(self, user_input):
        if not user_input.strip() or len(user_input.strip()) <= 1:
            return ""

        self.conversation_history.append({"role": "user", "content": user_input})
        
        try:
            response = ollama.chat(
                model=self.model_name,
                messages=self.conversation_history,
                options={
                    "temperature": 0.8, # Harbi muhabbetler için yaratıcılığı hafif artırdık, daha doğal konuşsun
                    "top_p": 0.9
                }
            )
            
            ai_response = response['message']['content'].strip()
            self.conversation_history.append({"role": "assistant", "content": ai_response})
            
            # Hafıza Sınırı (Sistem promptunu asla kaybetmiyoruz)
            if len(self.conversation_history) > 10:
                self.conversation_history = [self.conversation_history[0]] + self.conversation_history[-8:]
                
            return ai_response
            
        except Exception as e:
            return f"Bağlantı hatası: {str(e)}"

    def clear_history(self):
        # Hafıza temizlendiğinde de yeni Jarvis kişiliğini koruyoruz kanka!
        self.conversation_history = [{"role": "system", "content": self.system_prompt}]