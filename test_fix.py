from xml_generator import XMLGenerator
import os

def test_cleaning():
    # String with NULL byte and control characters
    bad_string = "Hello\x00World\x08This is a test\x0Bwith illegal\x1Fchars."
    print(f"Original string length: {len(bad_string)}")
    
    gen = XMLGenerator({"title": "Test Doc"})
    gen.add_page(1, bad_string)
    
    try:
        xml_out = gen.get_xml_string()
        print("Success! XML generated without error.")
        print(f"Cleaned XML contains: {xml_out}")
        
        # Verify characters are gone
        illegal = [chr(0), chr(8), chr(11), chr(31)]
        for char in illegal:
            if char in xml_out:
                print(f"FAILURE: Illegal character {repr(char)} still present!")
                return
        print("Verification PASSED: All illegal characters removed.")
        
    except Exception as e:
        print(f"FAILURE: XML generation failed: {e}")

if __name__ == "__main__":
    test_cleaning()
