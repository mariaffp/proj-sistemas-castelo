from flask import Flask

app = Flask(__name__)
@app.route("/")
def inicio():
    return "uma rota"
if __name__ == "__main__":
    app.run(debug = True)