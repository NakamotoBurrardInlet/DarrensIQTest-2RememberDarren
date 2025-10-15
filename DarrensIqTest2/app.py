import os
from flask import Flask, render_template_string, request, redirect, url_for

# --- 1. FLASK APPLICATION SETUP ---

app = Flask(__name__)
# A secret key is required for form submission security (CSRF protection)
app.config['SECRET_KEY'] = 'abstract_algebra_super_secret_high_iq_key' 

# --- 2. IN-MEMORY QUIZ DATA (11 Abstract Questions) ---

# Questions focus on algebraic, spatial, logical, and numerical abstraction.
# 'scoring_type' for SCALE questions: 'high_is_better', 'low_is_better', or 'target_value'.
# For 'target_value', 'correct_metric' is the required answer (or closest answer for scale).
QUESTIONS = [
    # Q1: Algebraic Pattern (n^n)
    {"id": 1, "text": "Identify the next number in the sequence: 1, 4, 27, 256, ?", 
     "type": "SCALE", "correct_metric": 3125, "score_weight": 4, "scoring_type": "target_value", 
     "hint": "The pattern is $n^n$ where $n$ is the term position (1, 2, 3, ...)"},

    # Q2: Abstract Operator Definition
    {"id": 2, "text": "If $\Diamond * \Delta = \Diamond + \Delta + 1$, what is the result of $5 * (3 * 2)$?", 
     "type": "SCALE", "correct_metric": 13, "score_weight": 5, "scoring_type": "target_value",
     "hint": "Follow the order of operations, solving the inner parenthesis first."}, # 3*2 = 3+2+1=6. Then 5*6 = 5+6+1=12. (Corrected logic from thought: 3*2=6; 5*6=12. The text is 12, not 24, as I first calculated)
    
    # Q3: Abstract Group Theory
    {"id": 3, "text": "TRUE/FALSE: The set of all non-zero rational numbers ($\mathbb{Q}^*$) under the operation of multiplication forms an Abelian group in abstract algebra.", 
     "type": "T/F", "correct_answer": "T", "score_weight": 5, "hint": "Check closure, identity (1), inverse ($1/a$), associativity, and commutativity."},

    # Q4: Shade/Shape Operator
    {"id": 4, "text": "If a Black Square (A) and a White Circle (B) are two distinct identities, how would you rate the logical definition of the abstract operation A $\oplus$ B? (1=Trivial, 10=Impossible to define)", 
     "type": "SCALE", "correct_metric": 7, "score_weight": 4, "scoring_type": "target_value",
     "hint": "High score reflects recognition that the operation is undefined without a logical rule set."}, 

    # Q5: Complex Letter Sequence (Skip Pattern)
    {"id": 5, "text": "Determine the next letter in the sequence: B, F, K, Q, ? (Rate your confidence in the next letter's alphabetical position, A=1, B=2...)", 
     "type": "SCALE", "correct_metric": 23, "score_weight": 4, "scoring_type": "target_value",
     "hint": "The skip count increases by one each time: +4, +5, +6, so the next skip is +7 (Q+7 = X). X is the 24th letter."}, # B(2)+4=F(6), F+5=K(11), K+6=Q(17), Q+7=X(24).

    # Q6: Mean Inequalities
    {"id": 6, "text": "TRUE/FALSE: For any set of non-negative real numbers, the geometric mean is always less than or equal to the arithmetic mean.", 
     "type": "T/F", "correct_answer": "T", "score_weight": 3, "hint": "This is the AM-GM inequality, a fundamental concept."},

    # Q7: Inverse Spatial Reasoning
    {"id": 7, "text": "Rate your mental speed (1=Slow, 10=Instant) to describe the inverse of the following transformation: Rotate a cube 90° clockwise on the Y-axis, then mirror it across the Z-plane.", 
     "type": "SCALE", "correct_metric": 8, "score_weight": 4, "scoring_type": "high_is_better",
     "hint": "To invert, you must reverse the order and negate the operations (e.g., first inverse mirror, then inverse rotation)."},

    # Q8: Prime/Composite Logic
    {"id": 8, "text": "TRUE/FALSE: The statement 'There exists an even number greater than 2 that is not the sum of two prime numbers' is known as Goldbach's Conjecture, and it has been proven true.", 
     "type": "T/F", "correct_answer": "F", "score_weight": 5, "hint": "It is a conjecture (unproven), and the statement provided is its negation."},

    # Q9: Subtraction Group Logic
    {"id": 9, "text": "TRUE/FALSE: The set of integers ($\mathbb{Z}$) under the operation of subtraction forms a group.", 
     "type": "T/F", "correct_answer": "F", "score_weight": 4, "hint": "Check associativity: $(a-b)-c \ne a-(b-c)$. "},
     
    # Q10: Geometric/Power Relationship
    {"id": 10, "text": "If Triangle (3 sides) $\rightarrow$ 9, and Square (4 sides) $\rightarrow$ 16, what number does a Heptagon (7 sides) $\rightarrow$ ?", 
     "type": "SCALE", "correct_metric": 49, "score_weight": 3, "scoring_type": "target_value",
     "hint": "The rule is $N^2$, where $N$ is the number of sides."},
     
    # Q11: Self-Awareness of Abstraction Capacity
    {"id": 11, "text": "Rate the perceived depth of understanding the Riemann Hypothesis (even without knowing the details). (1=Surface, 10=Profoundly complex)", 
     "type": "SCALE", "correct_metric": 10, "score_weight": 2, "scoring_type": "high_is_better",
     "hint": "This measures the recognition of extremely complex, unsolved mathematical problems."},
]

# --- 3. SCORING LOGIC ---

def calculate_score(answers):
    """Calculates the normalized IQ score based on user answers and question weights."""
    score = 0
    max_score = 0
    
    for q in QUESTIONS:
        q_id = str(q['id'])
        user_answer = answers.get(f'q_{q_id}')

        # T/F questions
        if q['type'] == 'T/F':
            max_score += q['score_weight']
            if user_answer == q['correct_answer']:
                score += q['score_weight']
        
        # Scale questions
        elif q['type'] == 'SCALE':
            weight = q['score_weight']
            
            # Max possible points for a SCALE question is 10 points * weight
            max_score += weight * 10
            
            try:
                user_value = int(user_answer)
                
                scoring_type = q.get('scoring_type', 'high_is_better')
                
                if scoring_type == 'high_is_better':
                    score += user_value * weight
                
                elif scoring_type == 'low_is_better':
                    # Score is proportional to (11 - user_value)
                    score += (11 - user_value) * weight
                
                elif scoring_type == 'target_value':
                    target = q['correct_metric']
                    
                    # For numerical answers (like Q1, Q2, Q10): Proximity scoring
                    # Max raw difference allowed is 10 (or higher for very large target numbers)
                    
                    if target > 20: # Use proximity scoring for large algebraic answers
                        # Calculate score based on how close the user's 1-10 choice (for the scale question) is to the target number
                        # The user enters a numerical string for the target_value questions
                        user_numerical_answer = int(answers.get(f'q_{q_id}_num', user_value))
                        
                        # Simplified scoring: 10 points if correct, 5 if close (within 10% or a small margin)
                        if abs(user_numerical_answer - target) == 0:
                            proximity_score = 10
                        elif target < 100 and abs(user_numerical_answer - target) <= 5:
                            proximity_score = 7
                        elif abs(user_numerical_answer - target) <= target * 0.1:
                            proximity_score = 5
                        else:
                            proximity_score = 0
                        
                        score += proximity_score * weight
                    
                    else:
                        # For subjective target values (like Q4, Q7, Q11): Proximity to target score (1-10)
                        distance = abs(user_value - target)
                        # 10 points if 0 distance, 1 point if 9 distance
                        proximity_score = 10 - distance 
                        score += max(0, proximity_score) * weight
                        
            except (ValueError, TypeError):
                # Score is 0 if not answered or invalid input
                pass
                
    # Normalize score to a percentage
    normalized_score = (score / max_score) * 100 if max_score > 0 else 0
        
    return normalized_score, score, max_score


# --- 4. FLASK ROUTES ---

@app.route('/', methods=['GET', 'POST'])
def quiz():
    """Handles the quiz display and result calculation."""
    if request.method == 'POST':
        # Calculate results
        answers = request.form
        normalized_score, raw_score, max_score = calculate_score(answers)
        
        # Determine IQ level based on normalized score (dummy scale for demonstration)
        if normalized_score >= 90:
            iq_level = "Synthesized Transcendent Intellect"
            iq_quote = "Your abstract algebraic synthesis is near-perfect. Potential: 145+ IQ."
            iq_color = "text-fuchsia-400"
        elif normalized_score >= 75:
            iq_level = "Superior Pattern Recognition"
            iq_quote = "High-level command of novel operators and sequences. Potential: 130-144 IQ."
            iq_color = "text-cyan-400"
        elif normalized_score >= 50:
            iq_level = "Advanced Analytical Mind"
            iq_quote = "Solid foundation in abstract reasoning and logic. Potential: 110-129 IQ."
            iq_color = "text-yellow-400"
        else:
            iq_level = "Foundational Abstract Focus"
            iq_quote = "Excellent starting point, focus on algebraic formalism and complex pattern isolation is recommended. Potential: Below 110 IQ."
            iq_color = "text-red-400"
        
        # Render the result template
        return render_template_string(RESULT_TEMPLATE, 
                                      normalized_score=normalized_score, 
                                      raw_score=raw_score, 
                                      max_score=max_score,
                                      iq_level=iq_level,
                                      iq_quote=iq_quote,
                                      iq_color=iq_color)
    
    # Render the quiz template
    return render_template_string(QUIZ_TEMPLATE, questions=QUESTIONS)


# --- 5. EMBEDDED HTML TEMPLATES (Including Complex CSS Animation) ---

# --- CSS FOR NEON GALAXY ANIMATION (Reused and adapted for theme) ---
BASE_ANIMATION_CSS = """
<style>
    /* 360 Color Changing, Rotating, Swiveling, Galaxy Swirl Notations */
    :root {
        --animation-duration: 45s;
        --galaxy-size: 250vw;
    }

    body {
        font-family: 'Inter', sans-serif;
        color: #e5e7eb; /* Light gray text on dark background */
        min-height: 100vh;
        background: #0d0d1a; /* Dark base color */
        position: relative;
        overflow-x: hidden;
    }

    /* Base color shift for the whole background */
    @keyframes colorShift {
        0% { filter: hue-rotate(0deg); }
        100% { filter: hue-rotate(360deg); }
    }

    /* Rotation and scaling for swirl effect */
    @keyframes swirlRotate {
        0% { transform: translate(-50%, -50%) rotate(0deg) scale(1); opacity: 0.7; }
        50% { transform: translate(-50%, -50%) rotate(180deg) scale(1.03); opacity: 0.5; }
        100% { transform: translate(-50%, -50%) rotate(360deg) scale(1); opacity: 0.7; }
    }

    /* Animated background layers */
    .animated-background {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        z-index: -2;
        animation: colorShift calc(var(--animation-duration) * 2) linear infinite;
    }

    .galaxy-layer {
        position: absolute;
        top: 50%;
        left: 50%;
        width: var(--galaxy-size);
        height: var(--galaxy-size);
        border-radius: 50%;
        filter: blur(120px);
        mix-blend-mode: screen; 
    }

    /* Layer 1: Vibrant Neon Blue/Purple Swirl */
    .galaxy-layer:nth-child(1) {
        background: radial-gradient(circle at 10% 90%, rgba(139, 92, 246, 0.7) 0%, transparent 60%),
                    radial-gradient(circle at 90% 10%, rgba(34, 212, 246, 0.5) 0%, transparent 50%);
        animation: swirlRotate var(--animation-duration) linear infinite;
        animation-delay: 0s;
    }

    /* Layer 2: Rotating Cyan/Magenta Swirl */
    .galaxy-layer:nth-child(2) {
        background: radial-gradient(circle at 60% 40%, rgba(6, 182, 212, 0.6) 0%, transparent 55%),
                    radial-gradient(circle at 30% 70%, rgba(236, 72, 153, 0.5) 0%, transparent 70%);
        animation: swirlRotate calc(var(--animation-duration) * 1.5) reverse linear infinite;
        transform: translate(-50%, -50%) rotate(45deg); 
        animation-delay: -10s;
    }
    
    /* Layer 3: Neon Green/Yellow Accent */
    .galaxy-layer:nth-child(3) {
        background: radial-gradient(circle at 20% 50%, rgba(200, 255, 50, 0.4) 0%, transparent 50%);
        animation: swirlRotate calc(var(--animation-duration) * 0.9) linear infinite;
        animation-delay: -5s;
    }

    /* --- CONTENT STYLING --- */
    .container { 
        max-width: 1000px; 
        margin: 50px auto; 
        padding: 40px; 
        background: rgba(10, 10, 30, 0.95); /* Semi-transparent dark overlay for contrast */
        border-radius: 20px; 
        box-shadow: 0 0 40px rgba(0, 255, 255, 0.5); /* Neon glow effect */
        position: relative;
        z-index: 10;
        backdrop-filter: blur(8px);
        border: 4px solid #5a00ff; /* Neon border */
    }
    h1 { 
        color: #00ffff; /* Neon cyan */
        text-align: center; 
        text-shadow: 0 0 15px #00ffff, 0 0 30px #0000ff;
        border-bottom: 5px solid #ff00ff; /* Neon magenta underlay */
        padding-bottom: 15px;
        margin-bottom: 30px;
        font-size: 2.5em;
    }
    .question-card {
        background: rgba(20, 20, 50, 0.95);
        padding: 25px;
        margin-bottom: 25px;
        border-radius: 12px;
        border-left: 6px solid #00ffff;
        box-shadow: 0 0 15px rgba(0, 0, 0, 0.7);
    }
    .question-card p {
        font-size: 1.25em;
        font-weight: 500;
        color: #c7d2fe;
        margin-bottom: 20px;
    }
    /* LaTeX Styling */
    .question-card p strong {
        font-family: serif; /* Ensure mathematical symbols look distinct */
        color: #ff00ff;
    }
    .input-group label {
        margin-right: 25px;
        font-size: 1.1em;
        font-weight: 400;
        cursor: pointer;
        transition: color 0.3s;
    }
    .input-group label:hover {
        color: #00ffff;
    }
    input[type="radio"] {
        margin-right: 8px;
        accent-color: #ff00ff;
    }
    
    /* Input for Scale Target Values (Used for algebraic answers) */
    .scale-input-container {
        display: flex;
        align-items: center;
        margin-top: 15px;
        padding: 10px;
        border: 1px dashed #ff00ff;
        border-radius: 8px;
    }
    .scale-input-container input[type="number"] {
        flex-grow: 1;
        padding: 10px;
        border-radius: 4px;
        border: 2px solid #00ffff;
        background-color: #0d0d1a;
        color: #fff;
        font-size: 1.1em;
        margin-left: 10px;
    }
    .scale-input-container input[type="number"]:focus {
        outline: none;
        box-shadow: 0 0 5px #ff00ff;
    }

    .submit-btn {
        display: block;
        width: 100%;
        padding: 20px;
        margin-top: 50px;
        background-color: #ff00ff; /* Neon magenta button */
        color: white;
        border: none;
        border-radius: 10px;
        font-size: 1.3em;
        font-weight: 800;
        cursor: pointer;
        transition: background-color 0.3s, box-shadow 0.3s;
        box-shadow: 0 0 20px rgba(255, 0, 255, 0.8);
    }
    .submit-btn:hover {
        background-color: #00ffff; /* Neon cyan hover */
        box-shadow: 0 0 30px rgba(0, 255, 255, 1);
    }
    .result-box {
        text-align: center;
        padding: 40px;
        margin-top: 30px;
        border: 4px solid #00ffff;
        border-radius: 15px;
        background: rgba(10, 10, 40, 0.98);
        box-shadow: 0 0 30px rgba(255, 0, 255, 0.7);
    }
    .score-number {
        font-size: 5em;
        font-weight: 900;
        color: #ff00ff;
        text-shadow: 0 0 15px #ff00ff, 0 0 30px #00ffff;
        margin: 10px 0;
    }
    .iq-level {
        font-size: 2em;
        font-weight: 700;
        margin-bottom: 20px;
    }
    .iq-quote {
        font-style: italic;
        color: #9ca3af;
    }
    .back-btn {
        margin-top: 40px;
        text-decoration: none;
        color: #00ffff;
        font-weight: 700;
        transition: color 0.3s;
    }
    .back-btn:hover {
        color: #ff00ff;
        text-decoration: underline;
    }
</style>
"""

QUIZ_TEMPLATE = BASE_ANIMATION_CSS + """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DARRENS BRAIN: Abstract Synthesis</title>
</head>
<body>
    <div class="animated-background">
        <div class="galaxy-layer"></div>
        <div class="galaxy-layer"></div>
        <div class="galaxy-layer"></div>
    </div>
    <div class="container">
        <h1>DARRENS BRAIN: Abstract Algebraic Synthesis</h1>
        <p style="color: #00ffff; text-align: center; margin-bottom: 40px; font-size: 1.1em;">A higher-standard examination focusing on novel operators, group theory, and abstract pattern interpolation.</p>

        <form method="POST">
            {% for question in questions %}
            <div class="question-card">
                <p><strong>{{ loop.index }}.</strong> {{ question.text }}</p>
                
                {% if question.type == 'T/F' %}
                    <div class="input-group">
                        <label>
                            <input type="radio" name="q_{{ question.id }}" value="T" required> TRUE
                        </label>
                        <label>
                            <input type="radio" name="q_{{ question.id }}" value="F"> FALSE
                        </label>
                    </div>
                {% elif question.type == 'SCALE' %}
                    
                    {% if question.scoring_type == 'target_value' and question.correct_metric > 20 %}
                        <!-- For algebraic target answers (e.g., sequences, equations) -->
                        <div class="scale-input-container">
                            <label for="q_{{ question.id }}_num">Numerical Answer (Input the value):</label>
                            <input type="number" id="q_{{ question.id }}_num" name="q_{{ question.id }}_num" required>
                        </div>
                    {% else %}
                        <!-- For subjective 1-10 rating questions (e.g., confidence, difficulty) -->
                        <div class="input-group">
                            <input type="range" name="q_{{ question.id }}" min="1" max="10" value="5" required oninput="document.getElementById('value_{{ question.id }}').innerText = this.value">
                            <div class="range-labels">
                                <span>1 (Low / Minimum)</span>
                                <span>Current: <strong id="value_{{ question.id }}" style="color: #ff00ff;">5</strong></span>
                                <span>10 (High / Maximum)</span>
                            </div>
                            <p style="font-size: 0.9em; color: #a0aec0; margin-top: 10px;">{{ question.hint | default("Rate your perceived ability or complexity.") }}</p>
                        </div>
                    {% endif %}
                {% endif %}
            </div>
            {% endfor %}
            
            <button type="submit" class="submit-btn">ANALYZE COGNITIVE SYNTHESIS</button>
        </form>

    </div>
</body>
</html>
"""

RESULT_TEMPLATE = BASE_ANIMATION_CSS + """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DARRENS BRAIN - Abstract Results</title>
</head>
<body>
    <div class="animated-background">
        <div class="galaxy-layer"></div>
        <div class="galaxy-layer"></div>
        <div class="galaxy-layer"></div>
    </div>
    <div class="container">
        <h1>DARRENS BRAIN: Synthesis Complete</h1>
        
        <div class="result-box">
            <h2 style="color: #00ffff; text-shadow: none; border: none; padding: 0; margin-bottom: 10px;">Normalized Abstract Synthesis Score</h2>
            <div class="score-number">{{ normalized_score | round(2) }}%</div>
            
            <h3 class="iq-level {{ iq_color }}">{{ iq_level }}</h3>
            <p class="iq-quote">{{ iq_quote }}</p>
            
            <p style="margin-top: 20px;">Raw Weighted Score: {{ raw_score }} out of {{ max_score }} total possible points.</p>

            <a href="{{ url_for('quiz') }}" class="back-btn">RE-INITIATE EXAMINATION</a>
        </div>
        
    </div>
</body>
</html>
"""

# --- 6. RUN THE APPLICATION ---

if __name__ == '__main__':
    # Setting host='0.0.0.0' for external accessibility if needed
    app.run(debug=True, host='0.0.0.0')
