# PlantCare
An AI assistant that answers practical plant care questions, from covering watering, sunlight, soil, pests, and troubleshooting for home gardeners and beginner plant owners.
 
## Team
| Name | GitHub username | Role |
|------|-----------------|------|
|Burhanudin Bin Saini|burhan-saini|Project Leader|
|Ahmad Irfan Bin Amir Affendy|Ashwalt-nanon|Domain specialist|
|Muhammad Zaqir Asymawi Bin Shamsul|ZaqirAsymawi|Frontend Developer|
|Gerald Boon Jun Hong|Hmokhmok|Model Integrator|
 
## Domain and dataset
Domain = Agriculture (plant care guide)  
Number of Q&A pairs = 110 pairs  
Data source  
1. https://github.com/biologiste95/plant-dataset/tree/plantDataSet
2. https://www.kaggle.com/datasets/aribashafaqat/plants-growth-and-care-recommendations

 
## Architecture
Dataset -> model/API -> retrieval -> user interface
 
## Model
AI Model = qwen3:4b-instruct 
Embedding model = nomic-embed-text  
Reason = Chosen AI model can follow instruction accurately 

## How to run
1. Clone the Repository  
= git clone YOUR_GITHUB_REPOSITORY_URL  
= cd PlantCareChatbot

2. Install Python Dependencies (see at PlantCareChatbot/requirement.txt)  
= python -m pip install Flask requests numpy

3. Download Required Ollama Models  
= ollama pull qwen3:4b-instruct  
= ollama pull nomic-embed-text  

Use the exact model tags supported by your Ollama installation.

4. Start Ollama, Make sure Ollama is running locally.

5. Run the Flask Application (open at visual studio code)  
= python app.py

6. Open the Chatbot
Open your browser and navigate to link given in terminal
 
## Demo
[click here to see video demo](https://drive.google.com/drive/folders/1DZo2y6It5-ttgz84WPQGHRZB2FI_sBJV)  
[MUST use google MOE account to view all video recording.]

 ## Slides Presentation
[click here to see Presentation Slides](https://www.canva.com/design/DAHb_wCmul4/wbohEh_8tP2kS5gmW1lv_Q/edit)
## Limitations
1. Deployment and Operational Challenge
-> Ollama Model & APIs are bounded by user’s own system parameters and hardware memory (VRAM/RAM)
3. Hallucinations and Confident Errors Limitations
->Language models predict plausible text rather than verifying truth. Without strict grounding in verified sources, a bot can invent policies, prices, or citations and state them convincingly
 
## GenAI use
1. ChatGPT, doing frame of coding for using Ollama
