from utils.case_converter import camel_case_to_snake_case


def test_camel_case_to_snake_case_examples():
    # Examples from the original docstring
    assert camel_case_to_snake_case("SomeSDK") == "some_sdk"
    assert camel_case_to_snake_case("RServoDrive") == "r_servo_drive"
    assert camel_case_to_snake_case("SDKDemo") == "sdk_demo"


def test_camel_case_to_snake_case_edge_cases():
    # Empty string should stay empty
    assert camel_case_to_snake_case("") == ""
    # Already snake_case should not be changed
    assert camel_case_to_snake_case("already_snake") == "already_snake"
    # Single capital letter
    assert camel_case_to_snake_case("X") == "x"
