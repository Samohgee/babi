from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from groq import Groq

API_KEY = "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"

client = Groq(
    api_key=API_KEY
)


class BabilonUI(BoxLayout):

    def send_message(self):

        msg = self.ids.user_input.text

        if not msg:
            return

        self.ids.chat.text += f"\nYou: {msg}\n"

        try:

            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "system",
                        "content":
                        "You are BABILON mobile AI assistant."
                    },
                    {
                        "role": "user",
                        "content": msg
                    }
                ]
            )

            reply = response.choices[
                0
            ].message.content

        except Exception as e:

            reply = str(e)

        self.ids.chat.text += (
            f"BABILON: {reply}\n"
        )

        self.ids.user_input.text = ""


class BabilonApp(App):

    def build(self):
        return BabilonUI()


BabilonApp().run()