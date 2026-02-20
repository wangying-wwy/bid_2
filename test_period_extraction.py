from ocr_utils import refine_period

def test_refine_period():
    test_cases = [
        ("2021年12月20日至2024年11月16日 (共1062天 )", "1062天"),
        ("服务周期为36个月", "1080天"),
        ("本合同工期为730日历天", "730天"),
        ("2022-01-01至2022-01-31", "30天"),
        ("2023.05.01-2023.05.10", "9天"),
        ("暂定一年", "暂定一年"),
        ("", None),
        (None, None)
    ]
    
    for input_text, expected in test_cases:
        result = refine_period(input_text)
        print(f"Input: {input_text}")
        print(f"Result: {result}")
        print(f"Expected: {expected}")
        assert result == expected
        print("--- Pass ---")

if __name__ == "__main__":
    try:
        test_refine_period()
        print("\nAll unit tests passed!")
    except AssertionError as e:
        print("\nTest failed!")
