from assistant import assistant_status

status = assistant_status()
print("OpenAI key configured:", status["has_api_key"])
print("NVIDIA key configured:", status["has_nvidia_api_key"])
