import requests
import os
import time

def test_ocr_endpoint():
    url = "http://localhost:5000/ocr/predict"
    file_path = "test.jpg"
    
    if not os.path.exists(file_path):
        print(f"Error: {file_path} not found. Please ensure test.jpg is in the directory.")
        return

    print(f"Sending {file_path} to {url}...")
    
    try:
        with open(file_path, 'rb') as f:
            files = {'image': f}
            start_time = time.time()
            response = requests.post(url, files=files)
            end_time = time.time()
            
        print(f"Request took {end_time - start_time:.2f} seconds")
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("Response JSON:")
            print(response.json())
        else:
            print("Error Response:")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("Failed to connect to localhost:5000. Is the Flask server running?")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    test_ocr_endpoint()
