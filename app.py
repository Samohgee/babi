import os
import socket
import subprocess
import requests
import whois
import PyPDF2

from flask import (
    Flask,
    request,
    jsonify,
    render_template_string,
    session,
    redirect
)

from groq import Groq
from binance.client import Client


# ==========================
# CONFIG
# ==========================
API_KEY = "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"
LOGIN_PASSWORD = "babilon2026"

client = Groq(api_key=API_KEY)

try:
    binance = Client()
    BINANCE_ONLINE = True
except:
    BINANCE_ONLINE = False

MEMORY_FILE = "memory.txt"

if not os.path.exists(MEMORY_FILE):
    open(MEMORY_FILE, "w").close()

app = Flask(__name__)
app.secret_key = "babilon_secure"


# ==========================
# UI
# ==========================
HTML = """
<!DOCTYPE html>
<html>
<head>
<title>BABILON AI</title>

<style>
body{
background:#050505;
color:gold;
font-family:Arial;
padding:20px;
}

#chat{
height:450px;
overflow:auto;
border:2px solid gold;
padding:15px;
background:#111;
border-radius:12px;
margin-bottom:15px;
}

input{
width:68%;
padding:14px;
background:#181818;
color:white;
border:2px solid gold;
border-radius:8px;
}

button{
padding:14px;
background:gold;
border:none;
border-radius:8px;
margin:4px;
cursor:pointer;
font-weight:bold;
}

.status{
color:lime;
font-weight:bold;
margin-bottom:15px;
}
</style>
</head>

<body>

<h1>BABILON AI</h1>

<div class="status">
SYSTEM ONLINE
</div>

<div id="chat"></div>

<input id="msg">
<input type="file" id="fileInput">

<br><br>

<button onclick="sendMsg()">SEND</button>
<button onclick="uploadFile()">UPLOAD</button>
<button onclick="startVoice()">🎤</button>

<br><br>

<button onclick="market('BTCUSDT')">BTC</button>
<button onclick="market('ETHUSDT')">ETH</button>

<button onclick="pcCommand('lock')">LOCK</button>
<button onclick="pcCommand('chrome')">CHROME</button>

<script>

function speak(text){
let s=new SpeechSynthesisUtterance(text);
window.speechSynthesis.speak(s);
}

function append(msg){
document.getElementById("chat").innerHTML+=msg;
}

function startVoice(){

if(!('webkitSpeechRecognition' in window)){
alert("Voice unsupported");
return;
}

const r=new webkitSpeechRecognition();

r.lang="en-US";
r.start();

r.onresult=function(e){
document.getElementById("msg").value=
e.results[0][0].transcript;

sendMsg();
}
}

async function sendMsg(){

let msg=document.getElementById("msg").value;

let res=await fetch("/chat",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({message:msg})
});

let data=await res.json();

append("<p><b>You:</b>"+msg+"</p>");
append("<p><b>BABILON:</b>"+data.reply+"</p>");

speak(data.reply);

document.getElementById("msg").value="";
}

async function uploadFile(){

let file=document.getElementById("fileInput").files[0];

let formData=new FormData();
formData.append("file",file);

let res=await fetch("/analyze",{
method:"POST",
body:formData
});

let data=await res.json();

append("<p><b>FILE:</b>"+data.reply+"</p>");

speak(data.reply);
}

async function market(symbol){

let res=await fetch("/market",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({symbol:symbol})
});

let data=await res.json();

append("<p><b>"+symbol+":</b>"+data.reply+"</p>");
}

async function pcCommand(cmd){

let res=await fetch("/pc",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({command:cmd})
});

let data=await res.json();

append("<p><b>SYSTEM:</b>"+data.reply+"</p>");
}

</script>

</body>
</html>
"""


@app.route("/login", methods=["GET","POST"])
def login():

    if request.method=="POST":

        if request.form["password"]==LOGIN_PASSWORD:
            session["logged_in"]=True
            return redirect("/")

    return """
    <body style='background:black;color:gold;text-align:center;padding:100px'>
    <h1>BABILON LOGIN</h1>
    <form method='post'>
    <input type='password' name='password'>
    <button>LOGIN</button>
    </form>
    </body>
    """


@app.route("/")
def home():

    if not session.get("logged_in"):
        return redirect("/login")

    return render_template_string(HTML)


@app.route("/chat", methods=["POST"])
def chat():

    msg=request.json["message"]

    with open(MEMORY_FILE,"r") as f:
        memory=f.read()

    response=client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role":"system",
                "content":f"BABILON memory:{memory}"
            },
            {
                "role":"user",
                "content":msg
            }
        ]
    )

    reply=response.choices[0].message.content

    with open(MEMORY_FILE,"a") as f:
        f.write(msg+"\\n"+reply+"\\n")

    return jsonify({"reply":reply})


@app.route("/analyze", methods=["POST"])
def analyze():

    file=request.files["file"]

    if file.filename.endswith(".pdf"):

        reader=PyPDF2.PdfReader(file)

        text=""

        for p in reader.pages:
            text+=p.extract_text()

    else:
        text=file.read().decode("utf-8")

    response=client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{
            "role":"user",
            "content":text[:12000]
        }]
    )

    return jsonify({
        "reply":
        response.choices[0].message.content
    })


@app.route("/market", methods=["POST"])
def market():

    if not BINANCE_ONLINE:
        return jsonify({
            "reply":
            "Binance unavailable on current network."
        })

    symbol=request.json["symbol"]

    klines=binance.get_klines(
        symbol=symbol,
        interval="15m",
        limit=20
    )

    closes=[float(k[4]) for k in klines]

    trend="bullish" if closes[-1]>closes[-2] else "bearish"

    return jsonify({
        "reply":
        f"{symbol} appears {trend}. Current {closes[-1]}"
    })


@app.route("/pc", methods=["POST"])
def pc():

    cmd=request.json["command"]

    if cmd=="lock":
        subprocess.call(
            "rundll32.exe user32.dll,LockWorkStation",
            shell=True
        )
        return jsonify({"reply":"Locked"})

    elif cmd=="chrome":
        subprocess.Popen(
            "start chrome",
            shell=True
        )
        return jsonify({"reply":"Chrome opened"})

    return jsonify({"reply":"Unknown command"})


app.run(
    host="0.0.0.0",
    port=int(os.environ.get("PORT",5000))
)