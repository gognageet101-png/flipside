import csv
import io
from flask import Flask, jsonify, request, send_from_directory
from analyzer import FlipsideAnalyzer, scan
from examples import get_example

app = Flask(__name__, static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


@app.route("/")
def home():
    return send_from_directory("static", "index.html")


@app.route("/api/example/<name>")
def example(name):
    return jsonify(get_example(name))


@app.route("/api/analyze", methods=["POST"])
def analyze():
    b = request.get_json(silent=True) or {}
    return jsonify(FlipsideAnalyzer(_rows(b), b.get("outcome"), b.get("treatment"), b.get("group")).run())


@app.route("/api/scan", methods=["POST"])
def scan_columns():
    b = request.get_json(silent=True) or {}
    return jsonify(scan(_rows(b), b.get("outcome"), b.get("treatment")))


def _rows(b):
    try:
        return list(csv.DictReader(io.StringIO(b.get("csv", ""))))
    except csv.Error:
        raise ValueError("Could not read that CSV. Check it has a header row.")


@app.errorhandler(ValueError)
def bad(e):
    return jsonify({"error": str(e)}), 400


@app.errorhandler(Exception)
def oops(e):
    return jsonify({"error": "Something went wrong. Check your file and column choices."}), 500


if __name__ == "__main__":
    app.run(debug=True)