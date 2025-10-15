##Error checking
import ast
from werkzeug.utils import secure_filename

def syntax_check(code):
    """
    Checks for syntax errors in the given Python code.
    """
    try:
        ast.parse(code)
        return ["No syntax errors detected."]
    except SyntaxError as e:
        return [f"Syntax Error: {e.msg} on line {e.lineno} "]

def semantic_check(filepath):
    """
    Performs basic semantic checks (e.g., undefined variables, incomplete operations).
    """
    errors = []
    with open(filepath, "r") as f:
        code = f.read()

    try:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            # Check for undefined variables
            if isinstance(node, ast.Name):
                if not hasattr(node, "id"):
                    errors.append(f"Semantic Error: Undefined variable '{node.id}' at line {node.lineno}.")
            # Check for binary operations
            if isinstance(node, ast.BinOp):
                left_operand = node.left
                right_operand = node.right
                # Incomplete operation: check if either operand is missing
                if isinstance(left_operand, ast.Constant) and left_operand.value is None:
                    errors.append(f"Semantic Error: Incomplete operation at line {node.lineno}, missing left operand.")
                if isinstance(right_operand, ast.Constant) and right_operand.value is None:
                    errors.append(f"Semantic Error: Incomplete operation at line {node.lineno}, missing right operand.")
    except Exception as e:
        errors.append(f"Semantic Parsing Error: {str(e)}")
    
    return errors or ["No semantic errors detected."]

def provide_references(error_message):
    """
    Provides references to solve specific errors.
    """
    references = {
        "Syntax Error": "Refer to the Python documentation: https://docs.python.org/3/reference/",
        "Undefined variable": "Learn about variable declaration: https://realpython.com/python-variables/",
        "Incomplete operation": "Understand Python operators: https://realpython.com/python-operators-expressions/",
    }
    for key, url in references.items():
        if key in error_message:
            return f"Reference: {url}"
    return "Reference: General Python guide - https://docs.python.org/3/"

## model checking 
import ast
import pickle
from keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow import keras
from sklearn.preprocessing import LabelEncoder

# Existing categories
categories = [
    "Preprocessing Models",  # 1
    "Visualization Tools",   # 2
    "Text Preprocessing",    # 3
    "Evaluation Metrics",    # 4
    "Data Splitting",        # 5
    "Dimensionality Reduction",  # 6
    "Feature Selection",     # 7
    "Deep Learning Frameworks",   # 8
    "Other tools",           # 9  
    "Math tools",            # 10
    "Classification Models", # 11
    "Regression Models",     # 12
    "Model Persistence",     # 13
    "Optimization Techniques"  # 14
]

# Load model and tokenizer
def load_lstm_model_and_tokenizer(model_path, tokenizer_path, label_encoder_path):
    with open(tokenizer_path, "rb") as file:
        tokenizer = pickle.load(file)
    with open(label_encoder_path, "rb") as file:
        label_encoder = pickle.load(file)
    model = keras.models.load_model(model_path)
    return model, tokenizer, label_encoder

# Function to classify imports
def lstm_classify(text, model, tokenizer, label_encoder, max_length, categories):
    text=text.split(".")[-1]
    sequence = tokenizer.texts_to_sequences([text])
    padded_sequence = pad_sequences(sequence, maxlen=max_length, padding="post")
    prediction = model.predict(padded_sequence)
    predicted_category_index = prediction.argmax(axis=1)[0]
    predicted_category_index = label_encoder.inverse_transform([predicted_category_index])[0]
    predicted_category_name = categories[predicted_category_index - 1]
    return predicted_category_name

# Analyze unnecessary imports and functions
def analyze_code_with_lstm(file_path, lstm_model, tokenizer, label_encoder, max_length, categories):
    with open(file_path, "r", encoding="utf-8") as file:
        code = file.read()

    tree = ast.parse(code)

    # Track imports and aliases
    imported_items = dict()
    alias_to_original = dict()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                alias_name = alias.asname if alias.asname else alias.name
                imported_items[alias_name] = alias.name
                alias_to_original[alias_name] = alias.name
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                alias_name = alias.asname if alias.asname else alias.name
                imported_items[alias_name] = f"{node.module}.{alias.name}"
                alias_to_original[alias_name] = f"{node.module}.{alias.name}"

    # Detect used imports
    used_items = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in alias_to_original:
            used_items.add(node.id)

    # Find unnecessary imports
    unnecessary_imports = [item for item in alias_to_original if item not in used_items]

    # Track function definitions and calls
    defined_functions = set()
    called_functions = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            defined_functions.add(node.name)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            called_functions.add(node.func.id)

    # Find unnecessary functions
    unnecessary_functions = defined_functions - called_functions

    # Classify imports
    categorized_imports = {}
    for item in used_items:
        original_name = alias_to_original[item]
        category_name = lstm_classify(original_name, lstm_model, tokenizer, label_encoder, max_length, categories)
        categorized_imports[original_name] = category_name

    # Return categorized imports, unnecessary imports, and unnecessary functions
    return categorized_imports, unnecessary_imports, unnecessary_functions

#Hyper Parameter checking 


import re
import inspect
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

def get_model_hyperparameters(model_class):
    """
    Retrieve hyperparameters from the model's constructor dynamically.
    """
    signature = inspect.signature(model_class.__init__)
    params = [param.name for param in signature.parameters.values() if param.name != 'self']
    return params

def extract_hyperparameters(model_params):
    """
    Extract hyperparameters from model initialization.
    """
    pattern = r"(\w+)\s*=\s*([\w\.]+)"
    params = re.findall(pattern, model_params)
    
    # Convert values
    extracted_params = {}
    for param in params:
        param_name, param_value = param
        if param_value.lower() == 'true' or param_value.lower() == 'false':
            extracted_params[param_name] = param_value.lower() == 'true'
        elif '.' in param_value:
            try:
                extracted_params[param_name] = float(param_value)
            except ValueError:
                continue
        else:
            try:
                extracted_params[param_name] = int(param_value)
            except ValueError:
                continue
    
    return extracted_params

def check_hyperparameters(model_name, params):
    """
    Check hyperparameters against dynamic validation logic.
    """
    warnings = []

    # Examples
    for param_name, param_value in params.items():
        if isinstance(param_value, int):
            if param_name == "n_estimators" and not (10 <= param_value <= 1000):
                warnings.append(f"Warning: {param_name} for {model_name} is {param_value}. Should be between 10 and 1000.")
            elif param_name == "max_depth" and not (1 <= param_value <= 50):
                warnings.append(f"Warning: {param_name} for {model_name} is {param_value}. Should be between 1 and 50.")
        elif isinstance(param_value, float):
            if param_name == "learning_rate" and not (0.01 <= param_value <= 0.3):
                warnings.append(f"Warning: {param_name} for {model_name} is {param_value}. Should be between 0.01 and 0.3.")

    return warnings

def analyze_code_for_hyperparameters(file_path):
    """
    Analyze the Python code file to check for hyperparameters used in models dynamically.
    """
    with open(file_path, "r", encoding="utf-8") as file:
        code = file.read()

    # Pattern to match model initialization
    model_pattern = r"(\w+)\s*=\s*(\w+\([^)]*\))"
    model_matches = re.findall(model_pattern, code)
    
    if not model_matches:
        return {"message": "No hyperparameter tuning found in the code."}

    all_warnings = []
    used_hyperparameters = {}

    for model_name, model_params in model_matches:
        params = extract_hyperparameters(model_params)
        if not params:
            continue  # Skip models with no hyperparameter tuning
        
        warnings = check_hyperparameters(model_name, params)
        all_warnings.extend([f"Model:{model_name},Hyperparameters:{params},warning:{warning}" for warning in warnings])

        # Save hyperparameters used for tuning
        used_hyperparameters[model_name] = params

    if not all_warnings:
        return {"message": "No issues in hyperparameter tuning.", "used_hyperparameters": used_hyperparameters}

    return {"warnings": all_warnings, "used_hyperparameters": used_hyperparameters}

## General Functions

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Helper function to handle file uploads
def handle_file_upload(file):
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)  # Ensure the folder exists
        file.save(file_path)
        return file_path
    return None

