import json
import math
import os
from uuid import uuid4

import redis
from flask import Flask, jsonify, request


app = Flask(__name__)

db = redis.Redis.from_url(
    os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)


@app.errorhandler(redis.exceptions.RedisError)
def handle_redis_error(error):
    app.logger.exception("Redis request failed")
    return jsonify(error="Redis unavailable"), 503


@app.post("/calculate")
def calculate():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Expected a JSON object"), 400

    a = data.get("a")
    b = data.get("b")
    operation = data.get("operation")

    for value in (a, b):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return jsonify(error="a and b must be numbers"), 400

    try:
        a = float(a)
        b = float(b)
    except (ValueError, OverflowError):
        return jsonify(error="Numbers are too large"), 400

    if not math.isfinite(a) or not math.isfinite(b):
        return jsonify(error="Numbers must be finite"), 400

    if operation == "+":
        result = a + b
    elif operation == "-":
        result = a - b
    elif operation == "*":
        result = a * b
    elif operation == "/":
        if b == 0:
            return jsonify(error="Division by zero"), 400
        result = a / b
    else:
        return jsonify(error="Supported operations: +, -, *, /"), 400

    if not math.isfinite(result):
        return jsonify(error="Result is too large"), 400

    calculation_id = uuid4().hex

    record = {
        "id": calculation_id,
        "a": a,
        "b": b,
        "operation": operation,
        "result": result,
    }

    db.set(
        f"calculation:{calculation_id}",
        json.dumps(record, allow_nan=False),
    )

    return jsonify(record), 201


@app.get("/calculations/<calculation_id>")
def get_calculation(calculation_id):
    saved_record = db.get(f"calculation:{calculation_id}")

    if saved_record is None:
        return jsonify(error="No calculation with this ID"), 404

    return jsonify(json.loads(saved_record)), 200


@app.get("/health")
def health():
    db.ping()
    return jsonify(status="ok"), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)