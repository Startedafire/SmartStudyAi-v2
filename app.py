from flask import Flask, render_template, jsonify, request, redirect, url_for, session, flash
from functools import wraps
from dotenv import load_dotenv
import os
from database import db, supabase

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-change-this-in-production')

# Mock user database for development (when Supabase is not configured)
MOCK_USERS = {
    'admin@smartstudy.ai': {
        'password': 'admin123',
        'first_name': 'Patrick',
        'last_name': 'Gaitera',
        'id': '550e8400-e29b-41d4-a716-446655440000'  # Mock UUID
    }
}

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Try Supabase authentication first
        if supabase:
            try:
                response = supabase.auth.sign_in_with_password({
                    "email": email,
                    "password": password
                })
                
                if response.user:
                    session['user_id'] = response.user.id
                    session['user_email'] = response.user.email
                    
                    # Get user metadata or use email for name
                    user_metadata = response.user.user_metadata or {}
                    first_name = user_metadata.get('first_name', email.split('@')[0])
                    last_name = user_metadata.get('last_name', '')
                    session['user_name'] = f"{first_name} {last_name}".strip()
                    
                    flash('Login successful!', 'success')
                    return redirect(url_for('dashboard'))
            except Exception as e:
                flash('Invalid email or password', 'error')
        else:
            # Fallback to mock authentication for development
            if email in MOCK_USERS and MOCK_USERS[email]['password'] == password:
                session['user_id'] = MOCK_USERS[email]['id']
                session['user_name'] = f"{MOCK_USERS[email]['first_name']} {MOCK_USERS[email]['last_name']}"
                session['user_email'] = email
                flash('Login successful! (Development Mode)', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid email or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['POST'])
def register():
    first_name = request.form.get('firstName')
    last_name = request.form.get('lastName')
    email = request.form.get('email')
    password = request.form.get('password')
    confirm_password = request.form.get('confirmPassword')
    
    # Basic validation
    if password != confirm_password:
        flash('Passwords do not match', 'error')
        return redirect(url_for('login'))
    
    if len(password) < 6:
        flash('Password must be at least 6 characters long', 'error')
        return redirect(url_for('login'))
    
    # Email format validation
    import re
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_pattern, email):
        flash('Please enter a valid email address', 'error')
        return redirect(url_for('login'))
    
    # Try Supabase registration first
    if supabase:
        try:
            response = supabase.auth.sign_up({
                "email": email,
                "password": password,
                "options": {
                    "data": {
                        "first_name": first_name,
                        "last_name": last_name
                    }
                }
            })
            
            if response.user:
                session['user_id'] = response.user.id
                session['user_name'] = f"{first_name} {last_name}"
                session['user_email'] = email
                flash('Account created successfully! Please check your email for verification.', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Registration failed. Please try again.', 'error')
                return redirect(url_for('login'))
        except Exception as e:
            error_message = str(e).lower()
            if 'already registered' in error_message or 'already exists' in error_message or 'user_already_exists' in error_message:
                flash(f'An account with email "{email}" already exists. Please login instead.', 'error')
            elif 'password' in error_message and ('weak' in error_message or 'short' in error_message):
                flash('Password is too weak. Please use at least 6 characters.', 'error')
            elif 'invalid' in error_message and 'email' in error_message:
                flash('Please enter a valid email address.', 'error')
            else:
                flash(f'Registration failed: {str(e)}', 'error')
            return redirect(url_for('login'))
    else:
        # Fallback to mock registration for development
        if email in MOCK_USERS:
            flash('Email already exists', 'error')
            return redirect(url_for('login'))
        
        # Create new mock user
        MOCK_USERS[email] = {
            'password': password,
            'first_name': first_name,
            'last_name': last_name,
            'id': f"mock-{len(MOCK_USERS) + 1}"
        }
        
        session['user_id'] = MOCK_USERS[email]['id']
        session['user_name'] = f"{first_name} {last_name}"
        session['user_email'] = email
        flash('Account created successfully! (Development Mode)', 'success')
        return redirect(url_for('dashboard'))

@app.route('/check-email', methods=['POST'])
def check_email():
    """API endpoint to check if email already exists"""
    email = request.json.get('email')
    
    if supabase:
        try:
            # Try to sign in with a dummy password to see if user exists
            # This is a workaround since Supabase doesn't have a direct "user exists" check
            response = supabase.auth.sign_in_with_password({
                "email": email,
                "password": "dummy_password_that_will_fail"
            })
        except Exception as e:
            error_message = str(e).lower()
            if 'invalid login credentials' in error_message:
                # User exists but password is wrong - this means email exists
                return jsonify({"exists": True})
            elif 'email not confirmed' in error_message:
                # User exists but hasn't confirmed email
                return jsonify({"exists": True})
            else:
                # User doesn't exist
                return jsonify({"exists": False})
    else:
        # Check mock users
        return jsonify({"exists": email in MOCK_USERS})

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    user_id = session.get('user_id')
    dashboard_data = db.get_dashboard_data(user_id)
    return render_template('dashboard.html', data=dashboard_data)

@app.route('/notes')
@login_required
def notes():
    return render_template('notes.html')

@app.route('/quiz')
@login_required
def quiz():
    user_id = session.get('user_id')
    selected_file_id = request.args.get('file')
    
    print(f"=== QUIZ ROUTE DEBUG FIXED ===")
    print(f"User ID: {user_id}")
    print(f"Selected File ID: {selected_file_id}")
    
    # Get user's files for the dropdown
    user_files = []
    user_quizzes = []
    selected_file = None
    
    if db.client and user_id:
        user_files = db.get_user_files(user_id)
        user_quizzes = db.get_user_quizzes(user_id)
        print(f"User files from database: {user_files}")
        print(f"User files found: {len(user_files) if user_files else 0}")
        print(f"User quizzes found: {len(user_quizzes) if user_quizzes else 0}")
        
        if selected_file_id:
            selected_file = next((f for f in user_files if f['id'] == selected_file_id), None)
            print(f"Selected file: {selected_file}")
    
    return render_template('quiz.html', user_files=user_files, user_quizzes=user_quizzes, selected_file=selected_file)

@app.route('/take-quiz/<quiz_id>')
@login_required
def take_quiz(quiz_id):
    """Take a specific quiz"""
    user_id = session.get('user_id')
    
    print(f"=== TAKE QUIZ DEBUG ===")
    print(f"Quiz ID: {quiz_id}")
    print(f"User ID: {user_id}")
    
    if db.client and user_id:
        quiz_result = db.get_quiz_with_questions(quiz_id, user_id)
        print(f"Quiz result: {quiz_result}")
        
        if quiz_result.get('success'):
            quiz_data = quiz_result['quiz']
            questions = quiz_result['questions']
            print(f"Questions found: {len(questions)}")
            print(f"Questions data: {questions}")
            
            return render_template('take_quiz.html', 
                                 quiz=quiz_data, 
                                 questions=questions)
        else:
            print(f"Quiz error: {quiz_result.get('error')}")
            flash(quiz_result.get('error', 'Quiz not found'), 'error')
            return redirect(url_for('quiz'))
    else:
        # Mock quiz for development
        mock_quiz = {
            'id': quiz_id,
            'title': 'Sample Quiz',
            'total_questions': 2
        }
        mock_questions = [
            {
                'id': '1',
                'question_text': 'What is 2 + 2?',
                'option_a': '3',
                'option_b': '4',
                'option_c': '5',
                'option_d': '6',
                'correct_answer': 'B',
                'question_order': 1
            },
            {
                'id': '2',
                'question_text': 'What is the capital of France?',
                'option_a': 'London',
                'option_b': 'Berlin',
                'option_c': 'Paris',
                'option_d': 'Madrid',
                'correct_answer': 'C',
                'question_order': 2
            }
        ]
        return render_template('take_quiz.html', quiz=mock_quiz, questions=mock_questions)

@app.route('/history')
@login_required
def history():
    """Show quiz history page"""
    user_id = session.get('user_id')
    
    if db.client and user_id:
        quiz_history = db.get_user_quiz_history(user_id)
        return render_template('history.html', quiz_history=quiz_history)
    else:
        # Mock data for development
        mock_history = [
            {
                'attempt_id': 'mock-1',
                'quiz_title': 'Sample Quiz 1',
                'file_name': 'notes.pdf',
                'score': 85,
                'formatted_date': 'October 29, 2025 at 2:30 PM'
            },
            {
                'attempt_id': 'mock-2', 
                'quiz_title': 'Sample Quiz 2',
                'file_name': 'study.png',
                'score': 92,
                'formatted_date': 'October 28, 2025 at 4:15 PM'
            }
        ]
        return render_template('history.html', quiz_history=mock_history)

@app.route('/history/<attempt_id>')
@login_required
def view_attempt(attempt_id):
    """View detailed results for a specific attempt"""
    user_id = session.get('user_id')
    
    if db.client and user_id:
        attempt_details = db.get_attempt_details(attempt_id, user_id)
        if attempt_details:
            return render_template('attempt_details.html', 
                                 attempt=attempt_details['attempt'],
                                 quiz_title=attempt_details['quiz_title'],
                                 question_results=attempt_details['question_results'])
        else:
            flash('Quiz attempt not found', 'error')
            return redirect(url_for('history'))
    else:
        flash('Unable to load attempt details', 'error')
        return redirect(url_for('history'))

@app.route('/statistics')
@login_required
def statistics():
    """Show comprehensive statistics page"""
    user_id = session.get('user_id')
    
    if db.client and user_id:
        stats = db.get_user_statistics(user_id)
        return render_template('statistics.html', stats=stats)
    else:
        # Mock data for development
        mock_stats = {
            'total_attempts': 15,
            'total_quizzes': 8,
            'average_score': 78.5,
            'best_score': 95,
            'worst_score': 45,
            'total_questions_answered': 150,
            'total_correct_answers': 118,
            'accuracy_rate': 78.7,
            'recent_attempts': [],
            'score_distribution': {'90-100': 3, '80-89': 5, '70-79': 4, '60-69': 2, '0-59': 1},
            'file_type_stats': {
                'image': {'attempts': 8, 'average_score': 82.1, 'best_score': 95},
                'pdf': {'attempts': 7, 'average_score': 74.3, 'best_score': 88}
            },
            'monthly_progress': [
                {'month': 'August', 'attempts': 3, 'average_score': 72.0},
                {'month': 'September', 'attempts': 6, 'average_score': 78.5},
                {'month': 'October', 'attempts': 6, 'average_score': 82.1}
            ]
        }
        return render_template('statistics.html', stats=mock_stats)

@app.route('/profile')
@login_required
def profile():
    user_id = session.get('user_id')
    
    # Default fallback data structure
    default_profile_data = {
        "stats": {
            "completed_quizzes": 0,
            "notes_created": 0,
            "streak_days": 0,
            "average_score": 0
        },
        "recent_attempts": [],
        "recent_files": []
    }
    
    # Get comprehensive profile data
    if db.client and user_id:
        try:
            profile_data = db.get_user_profile(user_id)
            # Check if the database returned an error
            if "error" in profile_data:
                print(f"Database error: {profile_data['error']}")
                profile_data = default_profile_data
            # Ensure the data has the expected structure
            elif "stats" not in profile_data:
                print("Warning: Database returned data without stats")
                profile_data = default_profile_data
        except Exception as e:
            print(f"Error getting profile data: {e}")
            profile_data = default_profile_data
    else:
        profile_data = default_profile_data
    
    return render_template('profile.html', profile_data=profile_data)

@app.route('/api/stats')
@login_required
def get_stats():
    user_id = session.get('user_id')
    
    # Get real user statistics from database
    if db.client and user_id:
        stats = db.get_user_stats(user_id)
    else:
        # Fallback to mock data for development
        stats = {
            'total_study_hours': 45,
            'completed_quizzes': 12,
            'notes_created': 28,
            'streak_days': 7,
            'average_score': 85.0
        }
    
    return jsonify(stats)

@app.route('/api/files')
@login_required
def get_files():
    user_id = session.get('user_id')
    
    if db.client and user_id:
        files = db.get_user_files(user_id)
        return jsonify({'files': files})
    else:
        # Mock data for development
        mock_files = [
            {
                'id': '1',
                'file_name': 'Introduction to Machine Learning.pdf',
                'file_type': 'pdf',
                'created_at': '2024-10-28T10:00:00Z',
                'file_size': 2048000
            },
            {
                'id': '2', 
                'file_name': 'Calculus Notes - Chapter 3.pdf',
                'file_type': 'pdf',
                'created_at': '2024-10-25T14:30:00Z',
                'file_size': 1536000
            }
        ]
        return jsonify({'files': mock_files})

@app.route('/api/quizzes')
@login_required  
def get_quizzes():
    user_id = session.get('user_id')
    
    if db.client and user_id:
        quizzes = db.get_user_quizzes(user_id)
        return jsonify({'quizzes': quizzes})
    else:
        # Mock data for development
        mock_quizzes = [
            {
                'id': '1',
                'title': 'ML Basics Quiz',
                'created_at': '2024-10-28T11:00:00Z',
                'note_id': '1'
            },
            {
                'id': '2',
                'title': 'Calculus Practice',
                'created_at': '2024-10-25T15:00:00Z', 
                'note_id': '2'
            }
        ]
        return jsonify({'quizzes': mock_quizzes})

@app.route('/api/upload', methods=['POST'])
@login_required
def upload_file():
    """Handle file uploads"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        
        # Validate file type
        allowed_extensions = {'pdf', 'txt', 'doc', 'docx', 'png', 'jpg', 'jpeg'}
        file_extension = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        
        if file_extension not in allowed_extensions:
            return jsonify({'success': False, 'error': 'File type not supported'}), 400
        
        # Get file info
        user_id = session.get('user_id')
        filename = file.filename
        
        # Read file content once
        file_content = file.read()
        file_size = len(file_content)
        
        # Debug: Check what we got from Flask
        print(f"Flask file content type: {type(file_content)}")
        print(f"Flask file content length: {len(file_content) if file_content else 0}")
        
        # Determine file type category
        file_type = 'pdf' if file_extension == 'pdf' else \
                   'image' if file_extension in {'png', 'jpg', 'jpeg'} else 'text'
        
        # Save file using database service
        if db.client:
            result = db.upload_file(user_id, filename, file_type, file_size, file_content)
            if result.get('success'):
                return jsonify({
                    'success': True, 
                    'message': 'File uploaded successfully',
                    'file_id': result.get('file_id')
                })
            else:
                return jsonify({'success': False, 'error': result.get('error', 'Upload failed')}), 500
        else:
            # Mock success for development
            return jsonify({
                'success': True,
                'message': 'File uploaded successfully (development mode)',
                'file_id': 'mock-' + filename
            })
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/files', methods=['GET'])
@login_required
def get_user_files():
    """Get user's uploaded files"""
    try:
        user_id = session.get('user_id')
        
        if db.client and user_id:
            files = db.get_user_files(user_id)
            return jsonify({'success': True, 'files': files})
        else:
            # Mock data for development
            mock_files = [
                {
                    'id': '1',
                    'name': 'Introduction to Machine Learning.pdf',
                    'type': 'pdf',
                    'size': '2.4 MB',
                    'uploaded_at': '2024-10-28T10:30:00Z'
                },
                {
                    'id': '2', 
                    'name': 'Calculus Notes.txt',
                    'type': 'text',
                    'size': '156 KB',
                    'uploaded_at': '2024-10-27T14:15:00Z'
                }
            ]
            return jsonify({'success': True, 'files': mock_files})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/files/<file_id>', methods=['DELETE'])
@login_required
def delete_file(file_id):
    """Delete a user's file"""
    try:
        user_id = session.get('user_id')
        
        if db.client and user_id:
            success = db.delete_file(user_id, file_id)
            if success:
                return jsonify({'success': True, 'message': 'File deleted successfully'})
            else:
                return jsonify({'success': False, 'error': 'File not found or permission denied'}), 404
        else:
            # Mock response for development
            return jsonify({'success': True, 'message': 'File deleted (development mode)'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/files/<file_id>/rename', methods=['PUT'])
@login_required
def rename_file(file_id):
    """Rename a file"""
    try:
        user_id = session.get('user_id')
        data = request.get_json()
        new_name = data.get('name', '').strip()
        
        if not new_name:
            return jsonify({'success': False, 'error': 'Name cannot be empty'}), 400
        
        if db.client:
            result = db.rename_file(user_id, file_id, new_name)
            if result:
                return jsonify({'success': True, 'message': 'File renamed successfully'})
            else:
                return jsonify({'success': False, 'error': 'File not found or permission denied'}), 404
        else:
            return jsonify({'success': True, 'message': 'File renamed (development mode)'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/quizzes/<quiz_id>/rename', methods=['PUT'])
@login_required
def rename_quiz(quiz_id):
    """Rename a quiz"""
    try:
        user_id = session.get('user_id')
        data = request.get_json()
        new_title = data.get('title', '').strip()
        
        if not new_title:
            return jsonify({'success': False, 'error': 'Title cannot be empty'}), 400
        
        if db.client:
            result = db.rename_quiz(user_id, quiz_id, new_title)
            if result:
                return jsonify({'success': True, 'message': 'Quiz renamed successfully'})
            else:
                return jsonify({'success': False, 'error': 'Quiz not found or permission denied'}), 404
        else:
            return jsonify({'success': True, 'message': 'Quiz renamed (development mode)'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/quizzes/<quiz_id>', methods=['DELETE'])
@login_required
def delete_quiz(quiz_id):
    """Delete a quiz"""
    try:
        user_id = session.get('user_id')
        
        if db.client:
            success = db.delete_quiz(user_id, quiz_id)
            if success:
                return jsonify({'success': True, 'message': 'Quiz deleted successfully'})
            else:
                return jsonify({'success': False, 'error': 'Quiz not found or permission denied'}), 404
        else:
            return jsonify({'success': True, 'message': 'Quiz deleted (development mode)'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/generate_quiz', methods=['POST'])
@app.route('/api/generate-quiz', methods=['POST'])
@login_required
def generate_quiz():
    """Generate a quiz from a file"""
    try:
        data = request.get_json()
        user_id = session.get('user_id')
        file_id = data.get('file_id')
        num_questions = data.get('num_questions', 10)
        custom_title = data.get('custom_title', '').strip()
        
        if not file_id:
            return jsonify({'success': False, 'error': 'File ID is required'}), 400
        
        # Get the file content/name
        if db.client and user_id:
            files = db.get_user_files(user_id)
            selected_file = next((f for f in files if f['id'] == file_id), None)
            
            if not selected_file:
                return jsonify({'success': False, 'error': 'File not found'}), 404
            
            # Generate quiz using the file
            quiz_result = db.generate_quiz_from_file(user_id, file_id, selected_file['name'], num_questions, custom_title)
            
            if quiz_result.get('success'):
                return jsonify({
                    'success': True, 
                    'quiz_id': quiz_result['quiz_id'],
                    'quiz_title': quiz_result.get('quiz_title', 'New Quiz'),
                    'message': 'Quiz generated successfully'
                })
            else:
                return jsonify({'success': False, 'error': quiz_result.get('error', 'Failed to generate quiz')}), 500
        else:
            # Mock response for development
            return jsonify({
                'success': True,
                'quiz_id': 'mock-quiz-123',
                'quiz_title': 'Mock Quiz',
                'message': 'Quiz generated (development mode)'
            })
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/submit-quiz', methods=['POST'])
@login_required
def submit_quiz():
    """Submit quiz answers and calculate score"""
    try:
        data = request.get_json()
        user_id = session.get('user_id')
        quiz_id = data.get('quiz_id')
        answers = data.get('answers', {})
        
        print(f"=== SUBMIT QUIZ DEBUG ===")
        print(f"User ID: {user_id}")
        print(f"Quiz ID: {quiz_id}")
        print(f"Answers: {answers}")
        
        if not quiz_id:
            return jsonify({'success': False, 'error': 'Quiz ID is required'}), 400
        
        if db.client and user_id:
            result = db.submit_quiz_answers(user_id, quiz_id, answers)
            print(f"Submit result: {result}")
            
            if result.get('success'):
                return jsonify({
                    'success': True,
                    'correct_answers': result['correct_answers'],
                    'total_questions': result['total_questions'],
                    'score': result['score'],
                    'attempt_id': result['attempt_id'],
                    'detailed_results': result.get('detailed_results', [])
                })
            else:
                return jsonify({'success': False, 'error': result.get('error', 'Failed to submit quiz')}), 500
        else:
            # Mock response for development
            correct_answers = sum(1 for answer in answers.values() if answer in ['A', 'B', 'C'])
            total_questions = len(answers) if answers else 2
            return jsonify({
                'success': True,
                'correct_answers': correct_answers,
                'total_questions': total_questions,
                'score': (correct_answers / total_questions) * 100 if total_questions > 0 else 0,
                'attempt_id': 'mock-attempt-123'
            })
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/debug/supabase')
def debug_supabase():
    """Debug route to check Supabase connection"""
    if not supabase:
        return jsonify({
            "status": "error",
            "message": "Supabase not configured",
            "supabase_url": os.getenv('SUPABASE_URL', 'Not set'),
            "supabase_key": "Set" if os.getenv('SUPABASE_KEY') else "Not set"
        })
    
    try:
        # Test connection by trying to get users count
        response = supabase.table('files').select('id').limit(1).execute()
        return jsonify({
            "status": "success", 
            "message": "Supabase connected successfully",
            "connection": "Active"
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Supabase connection failed: {str(e)}"
        })

# Notification API endpoints
@app.route('/api/notifications', methods=['GET'])
@login_required
def get_notifications():
    """Get user notifications"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': 'User not logged in'}), 401
        
        notifications = db.get_user_notifications(user_id)
        unread_count = db.get_unread_notification_count(user_id)
        
        return jsonify({
            'success': True,
            'notifications': notifications,
            'unread_count': unread_count
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/notifications/<notification_id>/read', methods=['PUT'])
@login_required
def mark_notification_read(notification_id):
    """Mark a notification as read"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': 'User not logged in'}), 401
        
        result = db.mark_notification_read(notification_id, user_id)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/notifications/mark-all-read', methods=['PUT'])
@login_required
def mark_all_notifications_read():
    """Mark all notifications as read"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': 'User not logged in'}), 401
        
        result = db.mark_all_notifications_read(user_id)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/setup/notifications', methods=['GET'])
def setup_notifications():
    """Setup notifications table - shows instructions"""
    return jsonify({
        'message': 'To set up notifications, run the SQL script in notifications_schema.sql in your Supabase SQL editor',
        'file': 'notifications_schema.sql',
        'instructions': [
            '1. Open your Supabase dashboard',
            '2. Go to SQL Editor',
            '3. Copy and paste the contents of notifications_schema.sql',
            '4. Run the query',
            '5. The notifications table will be created with proper RLS policies'
        ]
    })

@app.route('/test/notifications', methods=['GET'])
@login_required
def test_notifications():
    """Test notifications functionality"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': 'User not logged in'}), 401
        
        # Test creating a notification
        result = db.create_notification(
            user_id=user_id,
            title="Test Notification",
            message="This is a test notification to verify the system works",
            notification_type="test"
        )
        
        if result.get('success'):
            # Test getting notifications
            notifications = db.get_user_notifications(user_id)
            return jsonify({
                'success': True,
                'message': 'Notifications system is working',
                'created_notification': result,
                'total_notifications': len(notifications),
                'latest_notifications': notifications[:3]
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error'),
                'message': 'Notifications table may not exist. Please run the SQL script first.'
            })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    print("🚀 Starting SmartStudy AI...")
    print(f"📊 Supabase URL: {os.getenv('SUPABASE_URL', 'Not configured')}")
    print(f"🔑 Supabase Key: {'Configured' if os.getenv('SUPABASE_KEY') else 'Not configured'}")
    print(f"🔒 Secret Key: {'Configured' if os.getenv('SECRET_KEY') else 'Using default'}")
    app.run(debug=True, host='0.0.0.0', port=5000)