from app.services.caption_track_service import (
    _validate_caption_segments,
)

tests = [
    (
        "EMPTY TEXT",
        [{"text": "   ", "start_time": 0, "end_time": 1}],
    ),
    (
        "INVALID TIMESTAMP",
        [{"text": "Hello", "start_time": 2, "end_time": 1}],
    ),
    (
        "NEGATIVE TIMESTAMP",
        [{"text": "Hello", "start_time": -1, "end_time": 1}],
    ),
    (
        "INVALID EDIT FLAG",
        [
            {
                "text": "Hello",
                "start_time": 0,
                "end_time": 1,
                "is_edited": "yes",
            }
        ],
    ),
]

passed = 0

for name, data in tests:
    try:
        _validate_caption_segments(data)
        print(f"{name}: FAILED - invalid data accepted")
    except ValueError:
        print(f"{name}: PASSED - invalid data rejected")
        passed += 1

assert passed == 4, "Some validation tests failed"

print("ALL 4 VALIDATION TESTS PASSED")