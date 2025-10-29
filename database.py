from supabase import create_client, Client
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Supabase configuration
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')
SUPABASE_SERVICE_ROLE_KEY = os.getenv('SUPABASE_SERVICE_ROLE_KEY')

# Initialize Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY) if SUPABASE_URL and SUPABASE_KEY else None

# Initialize service role client for storage operations (bypasses RLS)
supabase_service: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY) if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY else None

class DatabaseService:
    def __init__(self):
        self.client = supabase
        self.service_client = supabase_service
    
    # User Methods
    def create_user_profile(self, user_id, email, first_name, last_name):
        """Create user profile after Supabase auth signup"""
        try:
            # Note: User creation is handled by Supabase Auth
            # We can add additional profile data if needed
            return {"success": True, "user_id": user_id}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_user_stats(self, user_id):
        """Get user statistics for dashboard"""
        try:
            # Get file count
            files_response = self.client.table('files').select('id').eq('user_id', user_id).execute()
            files_count = len(files_response.data)
            
            # Get quiz attempts with scores
            attempts_response = self.client.table('quiz_attempts').select('*').eq('user_id', user_id).execute()
            attempts = attempts_response.data
            
            completed_quizzes = len(attempts)
            total_score = sum(attempt['score'] for attempt in attempts)
            avg_score = (total_score / completed_quizzes) if completed_quizzes > 0 else 0
            
            # Calculate study streak (simplified - based on quiz attempts)
            streak_days = self.calculate_study_streak(user_id)
            
            return {
                "completed_quizzes": completed_quizzes,
                "notes_created": files_count,
                "streak_days": streak_days,
                "average_score": round(avg_score, 1)
            }
        except Exception as e:
            # Return default stats if database fails
            return {
                "completed_quizzes": 0,
                "notes_created": 0,
                "streak_days": 0,
                "average_score": 0
            }
    
    def calculate_study_streak(self, user_id):
        """Calculate consecutive days of study activity"""
        try:
            from datetime import datetime, timedelta
            
            # Get quiz attempts ordered by date (most recent first)
            response = self.client.table('quiz_attempts')\
                .select('attempt_date')\
                .eq('user_id', user_id)\
                .order('attempt_date', desc=True)\
                .execute()
            
            if not response.data:
                return 0
            
            # Convert attempt dates to date objects and get unique dates
            attempt_dates = set()
            for attempt in response.data:
                if attempt.get('attempt_date'):
                    try:
                        # Parse the date (handle both ISO format and date-only)
                        date_str = attempt['attempt_date']
                        if 'T' in date_str:
                            date_obj = datetime.fromisoformat(date_str.replace('Z', '')).date()
                        else:
                            date_obj = datetime.fromisoformat(date_str).date()
                        attempt_dates.add(date_obj)
                    except:
                        continue
            
            if not attempt_dates:
                return 0
            
            # Calculate consecutive days streak
            today = datetime.now().date()
            streak = 0
            current_date = today
            
            # Check if today has activity, if not start from yesterday
            if current_date not in attempt_dates:
                current_date = today - timedelta(days=1)
            
            # Count consecutive days backwards
            while current_date in attempt_dates:
                streak += 1
                current_date = current_date - timedelta(days=1)
            
            return streak
            
        except Exception as e:
            print(f"Error calculating streak: {e}")
            return 0
    
    def get_dashboard_data(self, user_id):
        """Get dashboard data including stats and streak information"""
        try:
            # Get basic user statistics
            stats = self.get_user_statistics(user_id)
            
            # Get file count
            files_response = self.client.table('files')\
                .select('id')\
                .eq('user_id', user_id)\
                .execute()
            
            files_count = len(files_response.data) if files_response.data else 0
            
            # Calculate study streak
            streak_days = self.calculate_study_streak(user_id)
            
            # Get recent activity for calendar (last 2 weeks as proper calendar)
            from datetime import datetime, timedelta
            today = datetime.now().date()
            calendar_data = []
            
            # Find the start of the current week (Monday)
            days_since_monday = today.weekday()  # Monday = 0, Sunday = 6
            week_start = today - timedelta(days=days_since_monday)
            
            # Generate 2 weeks (14 days) starting from the week start
            for i in range(14):
                date = week_start + timedelta(days=i)
                
                # Check if user had activity on this date
                activity_response = self.client.table('quiz_attempts')\
                    .select('id')\
                    .eq('user_id', user_id)\
                    .gte('attempt_date', date.isoformat())\
                    .lt('attempt_date', (date + timedelta(days=1)).isoformat())\
                    .execute()
                
                has_activity = len(activity_response.data) > 0 if activity_response.data else False
                
                calendar_data.append({
                    'date': date,
                    'day': date.day,
                    'has_activity': has_activity,
                    'is_today': date == today,
                    'is_current_month': date.month == today.month
                })
            
            return {
                'current_date': today.strftime("%B %d, %Y"),
                'streak_days': streak_days,
                'total_quizzes': stats.get('total_attempts', 0),
                'files_count': files_count,
                'average_score': stats.get('average_score', 0),
                'calendar_data': calendar_data
            }
            
        except Exception as e:
            print(f"Error getting dashboard data: {e}")
            from datetime import datetime
            return {
                'current_date': datetime.now().strftime("%B %d, %Y"),
                'streak_days': 0,
                'total_quizzes': 0,
                'files_count': 0,
                'average_score': 0,
                'calendar_data': []
            }
    
    # Files Methods
    def get_user_files(self, user_id):
        """Get all files for a user"""
        try:
            print(f"Getting files for user: {user_id}")
            response = self.client.table('files')\
                .select('*')\
                .eq('user_id', user_id)\
                .order('created_at', desc=True)\
                .execute()
            print(f"Files response data: {response.data}")
            print(f"Number of files found: {len(response.data) if response.data else 0}")
            return response.data
        except Exception as e:
            print(f"Error getting user files: {e}")
            return []
    
    def upload_file(self, user_id, file_name, file_type, file_size, file_content):
        """Upload file to Supabase Storage and record in database"""
        print(f"=== UPLOAD DEBUG START ===")
        print(f"User ID: {user_id}")
        print(f"File name: {file_name}")
        print(f"File type: {file_type}")
        print(f"File size: {file_size}")
        print(f"File content type: {type(file_content)}")
        print(f"File content length: {len(file_content) if file_content else 0}")
        
        try:
            import uuid
            
            # Generate unique filename
            file_id = str(uuid.uuid4())
            file_extension = file_name.rsplit('.', 1)[1].lower() if '.' in file_name else 'txt'
            storage_filename = f"{user_id}/{file_id}.{file_extension}"
            
            print(f"Generated storage filename: {storage_filename}")
            
            # Try to upload to Supabase Storage
            try:
                print(f"Uploading to Supabase Storage...")
                print(f"File content is bytes: {isinstance(file_content, bytes)}")
                print(f"Bucket: study-files")
                print(f"Path: {storage_filename}")
                
                # Use service role client for storage (bypasses RLS)
                storage_response = self.service_client.storage.from_('study-files').upload(
                    path=storage_filename,
                    file=file_content,
                    file_options={
                        "content-type": "image/png" if file_extension.lower() in ['png'] else "image/jpeg" if file_extension.lower() in ['jpg', 'jpeg'] else "application/pdf"
                    }
                )
                
                print(f"Storage upload successful: {storage_response}")
                
                # Get public URL using service client
                public_url_response = self.service_client.storage.from_('study-files').get_public_url(storage_filename)
                file_url = public_url_response
                print(f"File URL: {file_url}")
                
            except Exception as storage_error:
                print(f"Storage upload failed: {storage_error}")
                print(f"Error type: {type(storage_error)}")
                print(f"Error details: {vars(storage_error) if hasattr(storage_error, '__dict__') else 'No details'}")
                
                # Try a different approach - create a temporary client for this user
                try:
                    print(f"Trying alternative upload method...")
                    # For now, let's just use a simple upload without the RLS complexity
                    from io import BytesIO
                    file_obj = BytesIO(file_content)
                    file_obj.name = f"{file_id}.{file_extension}"
                    
                    storage_response = self.service_client.storage.from_('study-files').upload(
                        path=storage_filename,
                        file=file_obj
                    )
                    
                    file_url = self.service_client.storage.from_('study-files').get_public_url(storage_filename)
                    print(f"Alternative upload successful: {file_url}")
                    
                except Exception as alt_error:
                    print(f"Alternative upload also failed: {alt_error}")
                    # Use placeholder URL as fallback
                    file_url = f"local://uploads/{storage_filename}"
                    print(f"Using placeholder URL: {file_url}")
            
            # Map file types to match your schema constraints (pdf, image)
            if file_extension in ['png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp']:
                schema_file_type = 'image'
            elif file_extension == 'pdf':
                schema_file_type = 'pdf'
            else:
                # For unsupported types, we'll use 'pdf' as default since schema only allows pdf/image
                schema_file_type = 'pdf'
            
            # Record in database - matching your exact schema
            response = self.client.table('files').insert({
                'user_id': user_id,  # uuid, can be null
                'file_name': file_name,  # text, required
                'file_url': file_url,  # text, required  
                'file_type': schema_file_type,  # text, must be 'pdf' or 'image'
                'file_path': storage_filename,  # text, optional
                'file_size': file_size  # bigint, optional
                # created_at will be auto-generated by DEFAULT now()
                # id will be auto-generated by DEFAULT gen_random_uuid()
            }).execute()
            
            return {"success": True, "file_id": response.data[0]['id']}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def rename_file(self, user_id, file_id, new_name):
        """Rename a file (display name only)"""
        try:
            # Update file name in database
            response = self.client.table('files')\
                .update({'file_name': new_name.strip()})\
                .eq('id', file_id)\
                .eq('user_id', user_id)\
                .execute()
            
            return response.data[0] if response.data else None
        except Exception as e:
            print(f"Error renaming file: {e}")
            return None
    
    def upload_file_record(self, user_id, file_name, file_url, file_type, file_size=None):
        """Record file upload in database (legacy method)"""
        try:
            response = self.client.table('files').insert({
                'user_id': user_id,
                'file_name': file_name,
                'file_url': file_url,
                'file_type': file_type,
                'file_size': file_size
            }).execute()
            return {"success": True, "file_id": response.data[0]['id']}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_user_files(self, user_id):
        """Get all files uploaded by a user"""
        try:
            response = self.client.table('files').select('*').eq('user_id', user_id).order('created_at', desc=True).execute()
            
            files = []
            for file_record in response.data:
                # Format file size  
                size_bytes = file_record.get('file_size', 0) or 0
                if size_bytes < 1024:
                    size_str = f"{size_bytes} B"
                elif size_bytes < 1024 * 1024:
                    size_str = f"{size_bytes / 1024:.1f} KB"
                else:
                    size_str = f"{size_bytes / (1024 * 1024):.1f} MB"
                
                files.append({
                    'id': file_record['id'],
                    'name': file_record.get('file_name', 'Unknown'),  # Using correct column name
                    'type': file_record.get('file_type', 'unknown'),
                    'size': size_str,
                    'uploaded_at': file_record.get('created_at', 'Unknown'),
                    'url': file_record.get('file_url', '')  # Include the file URL
                })
            
            return files
            
        except Exception as e:
            print(f"Error getting user files: {e}")
            return []
    
    # Quiz Methods
    def get_user_quizzes(self, user_id):
        """Get all quizzes for files owned by user"""
        try:
            # First get all files owned by the user
            user_files = self.get_user_files(user_id)
            file_ids = [f['id'] for f in user_files]
            
            if not file_ids:
                return []
            
            # Then get all quizzes for those files (exclude deleted ones)
            response = self.client.table('quizzes')\
                .select('*')\
                .in_('note_id', file_ids)\
                .order('created_at', desc=True)\
                .execute()
            
            # Filter out deleted quizzes and add file information
            quizzes = []
            for quiz in response.data:
                # Skip deleted quizzes (marked with [DELETED] prefix)
                if quiz.get('title', '').startswith('[DELETED]'):
                    continue
                    
                # Find the associated file
                file_info = next((f for f in user_files if f['id'] == quiz['note_id']), None)
                if file_info:
                    quiz['file_name'] = file_info['name']
                    quiz['file_type'] = file_info['type']
                    quizzes.append(quiz)
            
            return quizzes
        except Exception as e:
            print(f"Error getting user quizzes: {e}")
            return []
    
    def create_quiz(self, note_id, title):
        """Create a new quiz from a file"""
        try:
            response = self.client.table('quizzes').insert({
                'note_id': note_id,
                'title': title
            }).execute()
            return {"success": True, "quiz_id": response.data[0]['id']}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_quiz_with_questions(self, quiz_id):
        """Get quiz details with all questions"""
        try:
            # Get quiz info
            quiz_response = self.client.table('quizzes')\
                .select('*')\
                .eq('id', quiz_id)\
                .single()\
                .execute()
            
            # Get questions
            questions_response = self.client.table('questions')\
                .select('*')\
                .eq('quiz_id', quiz_id)\
                .execute()
            
            quiz_data = quiz_response.data
            quiz_data['questions'] = questions_response.data
            return quiz_data
        except Exception as e:
            return None
    
    def save_quiz_attempt(self, quiz_id, user_id, score, answers):
        """Save quiz attempt and answers"""
        try:
            from datetime import datetime
            # Create attempt record
            attempt_response = self.client.table('quiz_attempts').insert({
                'quiz_id': quiz_id,
                'user_id': user_id,
                'score': score,
                'attempt_date': datetime.now().isoformat()
            }).execute()
            
            attempt_id = attempt_response.data[0]['id']
            
            # Save individual answers
            answer_records = []
            for answer in answers:
                answer_records.append({
                    'attempt_id': attempt_id,
                    'question_id': answer['question_id'],
                    'user_answer': answer['user_answer'],
                    'is_correct': answer['is_correct']
                })
            
            if answer_records:
                self.client.table('quiz_answers').insert(answer_records).execute()
            
            return {"success": True, "attempt_id": attempt_id}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_user_profile(self, user_id):
        """Get comprehensive user profile data"""
        try:
            # Get user stats
            stats = self.get_user_stats(user_id)
            
            # Get recent activity (last 10 quiz attempts)
            # Note: Using basic select without ordering since created_at may not exist
            recent_attempts = self.client.table('quiz_attempts').select('*').eq('user_id', user_id).limit(10).execute()
            
            # Get uploaded files  
            # Note: Using basic select without ordering since created_at may not exist
            recent_files = self.client.table('files').select('*').eq('user_id', user_id).limit(5).execute()
            
            return {
                "stats": stats,
                "recent_attempts": recent_attempts.data,
                "recent_files": recent_files.data
            }
        except Exception as e:
            return {"error": str(e)}
    

    
    def update_user_profile(self, user_id, profile_data):
        """Update user profile information"""
        try:
            # Note: For now, we'll store additional profile data in a separate table
            # if we need it. Supabase Auth handles basic user info.
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def delete_file(self, user_id, file_id):
        """Delete a file from both storage and database"""
        try:
            # First, get the file info to get the storage path
            file_response = self.client.table('files')\
                .select('*')\
                .eq('id', file_id)\
                .eq('user_id', user_id)\
                .execute()
            
            if not file_response.data:
                print(f"File not found: {file_id} for user {user_id}")
                return False
            
            file_data = file_response.data[0]
            file_path = file_data.get('file_path')
            
            print(f"Deleting file: {file_id}, path: {file_path}")
            
            # Delete from storage if we have a real file path
            if file_path and not file_data.get('file_url', '').startswith('local://'):
                try:
                    # Use service client to delete from storage
                    self.service_client.storage.from_('study-files').remove([file_path])
                    print(f"Deleted from storage: {file_path}")
                except Exception as storage_error:
                    print(f"Storage deletion failed (continuing anyway): {storage_error}")
            
            # Delete from database
            delete_response = self.client.table('files')\
                .delete()\
                .eq('id', file_id)\
                .eq('user_id', user_id)\
                .execute()
            
            print(f"Database deletion response: {delete_response}")
            return True
            
        except Exception as e:
            print(f"Error deleting file: {e}")
            return False
    
    def generate_quiz_from_file(self, user_id, file_id, file_name, num_questions=10, custom_title=None):
        """Generate a quiz from a file using AI OCR API"""
        try:
            import uuid
            import requests
            
            print(f"=== QUIZ GENERATION START ===")
            print(f"User ID: {user_id}")
            print(f"File ID: {file_id}")
            print(f"File Name: {file_name}")
            print(f"Number of Questions: {num_questions}")
            print(f"Custom Title: '{custom_title}'")
            
            # Get the file data from database
            file_response = self.client.table('files')\
                .select('*')\
                .eq('id', file_id)\
                .eq('user_id', user_id)\
                .execute()
            
            if not file_response.data:
                return {"success": False, "error": "File not found"}
            
            file_data = file_response.data[0]
            file_url = file_data.get('file_url')
            
            print(f"File URL: {file_url}")
            
            # Check if file has a real URL (not a placeholder)
            if not file_url or file_url.startswith('local://'):
                print("File has no real URL, using sample questions")
                # Fallback to sample questions
                sample_questions = self.generate_sample_questions(file_name, num_questions)
                return self.create_quiz_with_questions(user_id, file_id, file_name, sample_questions, num_questions, custom_title)
            
            # Download the file from Supabase Storage
            try:
                print("Downloading file from Supabase Storage...")
                file_response_download = requests.get(file_url)
                file_response_download.raise_for_status()
                file_content = file_response_download.content
                print(f"Downloaded file, size: {len(file_content)} bytes")
            except Exception as download_error:
                print(f"Failed to download file: {download_error}")
                # Fallback to sample questions
                sample_questions = self.generate_sample_questions(file_name, num_questions)
                return self.create_quiz_with_questions(user_id, file_id, file_name, sample_questions, num_questions, custom_title)
            
            # Call your AI OCR API
            try:
                print("Calling AI OCR API...")
                files = {'file': (file_name, file_content, 'application/octet-stream')}
                data = {'num_questions': str(num_questions)}
                
                ai_response = requests.post(
                    'http://127.0.0.1:8000/ocr-to-quiz',
                    files=files,
                    data=data,
                    timeout=60  # 60 second timeout
                )
                
                print(f"AI API Response Status: {ai_response.status_code}")
                
                if ai_response.status_code == 200:
                    ai_data = ai_response.json()
                    print(f"AI API Response: {ai_data}")
                    
                    # Extract questions from AI response
                    ai_questions = ai_data.get('quiz', {}).get('quiz', {}).get('questions', [])
                    
                    if ai_questions:
                        # Convert AI questions to our format
                        formatted_questions = []
                        for q in ai_questions:
                            formatted_questions.append({
                                'question': q.get('question', ''),
                                'options': [opt.get('text', '') for opt in q.get('options', [])],
                                'correct': q.get('answer', 'A')
                            })
                        
                        print(f"Successfully generated {len(formatted_questions)} AI questions")
                        return self.create_quiz_with_questions(user_id, file_id, file_name, formatted_questions, num_questions, custom_title)
                    else:
                        print("No questions in AI response, using sample questions")
                        sample_questions = self.generate_sample_questions(file_name, num_questions)
                        return self.create_quiz_with_questions(user_id, file_id, file_name, sample_questions, num_questions, custom_title)
                else:
                    print(f"AI API failed with status {ai_response.status_code}")
                    # Fallback to sample questions
                    sample_questions = self.generate_sample_questions(file_name, num_questions)
                    return self.create_quiz_with_questions(user_id, file_id, file_name, sample_questions, num_questions, custom_title)
                    
            except Exception as ai_error:
                print(f"AI API call failed: {ai_error}")
                # Fallback to sample questions
                sample_questions = self.generate_sample_questions(file_name, num_questions)
                return self.create_quiz_with_questions(user_id, file_id, file_name, sample_questions, num_questions, custom_title)
            
        except Exception as e:
            print(f"Error generating quiz: {e}")
            return {"success": False, "error": str(e)}
    
    def create_quiz_with_questions(self, user_id, file_id, file_name, questions, num_questions, custom_title=None):
        """Helper method to create quiz and insert questions"""
        try:
            import uuid
            
            # Create a new quiz record
            quiz_id = str(uuid.uuid4())
            quiz_title = custom_title if custom_title else f"Quiz: {file_name}"
            
            # Insert quiz record
            quiz_response = self.client.table('quizzes').insert({
                'id': quiz_id,
                'title': quiz_title,
                'note_id': file_id  # Using note_id column to store file_id
            }).execute()
            
            print(f"Created quiz record: {quiz_id}")
            
            # Insert questions
            questions_data = []
            for i, question_data in enumerate(questions):
                question_id = str(uuid.uuid4())
                
                # Extract options from the AI response format
                options = question_data.get('options', [])
                if isinstance(options, list) and len(options) > 0:
                    # Convert AI format options to simple format
                    option_texts = []
                    for opt in options:
                        if isinstance(opt, dict):
                            option_texts.append(opt.get('text', str(opt)))
                        else:
                            option_texts.append(str(opt))
                else:
                    option_texts = [f"Option {j+1}" for j in range(4)]
                
                # Ensure we have 4 options
                while len(option_texts) < 4:
                    option_texts.append(f"Option {len(option_texts) + 1}")
                
                # Get correct answer (handle both 'answer' and 'correct' keys)
                correct_answer = question_data.get('answer', question_data.get('correct', 'A'))
                
                questions_data.append({
                    'id': question_id,
                    'quiz_id': quiz_id,
                    'question': question_data.get('question', f'Question {i+1}'),
                    'choices': option_texts,  # Store as JSONB array
                    'correct_answer': correct_answer
                })
            
            if questions_data:
                questions_response = self.client.table('questions').insert(questions_data).execute()
                print(f"Inserted {len(questions_data)} questions")
            
            # Create notification for quiz ready (don't break if it fails)
            try:
                self.create_notification(
                    user_id=user_id,
                    title="Quiz Ready",
                    message=f'Your quiz "{quiz_title}" is ready to take!',
                    notification_type="quiz_ready",
                    quiz_id=quiz_id
                )
            except Exception as notif_error:
                print(f"Failed to create notification (quiz generation continues): {notif_error}")
            
            return {"success": True, "quiz_id": quiz_id, "quiz_title": quiz_title}
            
        except Exception as e:
            print(f"Error creating quiz with questions: {e}")
            return {"success": False, "error": str(e)}
    
    def generate_sample_questions(self, file_name, num_questions):
        """Generate sample questions based on file name (placeholder implementation)"""
        # This is a simple implementation - in reality, you'd analyze the file content
        base_questions = [
            {
                "question": f"What is the main topic covered in {file_name}?",
                "options": ["Topic A", "Topic B", "Topic C", "Topic D"],
                "correct": "A"
            },
            {
                "question": f"Which concept is most important in {file_name}?",
                "options": ["Concept 1", "Concept 2", "Concept 3", "Concept 4"],
                "correct": "B"
            },
            {
                "question": f"What is a key takeaway from {file_name}?",
                "options": ["Takeaway A", "Takeaway B", "Takeaway C", "Takeaway D"],
                "correct": "C"
            },
            {
                "question": f"How does {file_name} relate to the subject?",
                "options": ["Relation 1", "Relation 2", "Relation 3", "Relation 4"],
                "correct": "D"
            },
            {
                "question": f"What method is discussed in {file_name}?",
                "options": ["Method A", "Method B", "Method C", "Method D"],
                "correct": "A"
            }
        ]
        
        # Repeat and modify questions to reach the desired number
        questions = []
        for i in range(num_questions):
            base_q = base_questions[i % len(base_questions)]
            questions.append({
                "question": f"Question {i+1}: {base_q['question']}",
                "options": base_q['options'],
                "correct": base_q['correct']
            })
        
        return questions
    
    def get_quiz_with_questions(self, quiz_id, user_id):
        """Get quiz and its questions"""
        try:
            # Get quiz data (no user_id filter since quizzes table doesn't have user_id column)
            quiz_response = self.client.table('quizzes')\
                .select('*')\
                .eq('id', quiz_id)\
                .execute()
            
            if not quiz_response.data:
                return {"success": False, "error": "Quiz not found"}
            
            quiz = quiz_response.data[0]
            
            # Security: Check if the quiz belongs to a file owned by the user
            file_id = quiz.get('note_id')
            if file_id:
                user_files = self.get_user_files(user_id)
                file_ids = [f['id'] for f in user_files]
                if file_id not in file_ids:
                    return {"success": False, "error": "Quiz not found"}
            
            # Get questions
            questions_response = self.client.table('questions')\
                .select('*')\
                .eq('quiz_id', quiz_id)\
                .execute()
            
            questions = questions_response.data
            
            # Transform choices JSON array back to individual options for template compatibility
            for question in questions:
                choices = question.get('choices', [])
                
                # Ensure we have at least 4 choices
                while len(choices) < 4:
                    choices.append(f"Option {len(choices) + 1}")
                
                # Convert to individual option fields
                question['option_a'] = choices[0] if len(choices) > 0 else "Option A"
                question['option_b'] = choices[1] if len(choices) > 1 else "Option B" 
                question['option_c'] = choices[2] if len(choices) > 2 else "Option C"
                question['option_d'] = choices[3] if len(choices) > 3 else "Option D"
                
                # Also ensure we have question_text field (some templates might expect this)
                if 'question' in question and 'question_text' not in question:
                    question['question_text'] = question['question']
            
            return {
                "success": True,
                "quiz": quiz,
                "questions": questions
            }
            
        except Exception as e:
            print(f"Error getting quiz with questions: {e}")
            return {"success": False, "error": str(e)}
    
    def rename_quiz(self, user_id, quiz_id, new_title):
        """Rename a quiz title"""
        try:
            # Update quiz title in database
            response = self.client.table('quizzes')\
                .update({'title': new_title.strip()})\
                .eq('id', quiz_id)\
                .execute()
            
            return response.data[0] if response.data else None
        except Exception as e:
            print(f"Error renaming quiz: {e}")
            return None
    
    def delete_quiz(self, user_id, quiz_id):
        """Delete a quiz but preserve user's attempt history and streaks"""
        try:
            print(f"=== DELETING QUIZ (PRESERVING HISTORY) ===")
            print(f"User ID: {user_id}")
            print(f"Quiz ID: {quiz_id}")
            
            # Check if there are any attempts for this quiz
            attempts_response = self.client.table('quiz_attempts')\
                .select('id')\
                .eq('quiz_id', quiz_id)\
                .execute()
            
            attempt_count = len(attempts_response.data)
            print(f"Found {attempt_count} attempts for this quiz")
            
            if attempt_count > 0:
                print("PRESERVING USER HISTORY: Quiz attempts and scores will be kept for streaks/stats")
                # Don't delete attempts - they're part of user's learning history
                # Just mark the quiz as deleted but keep the relationship intact
                
                # Check if quiz table has a 'deleted' column, if not, we'll do a soft delete approach
                try:
                    # Try to add a deleted column (this will fail if it already exists, which is fine)
                    print("Attempting soft delete (marking as deleted)")
                    quiz_update = self.client.table('quizzes')\
                        .update({'title': f"[DELETED] {quiz_id[:8]}..."})\
                        .eq('id', quiz_id)\
                        .execute()
                    print(f"Marked quiz as deleted: {len(quiz_update.data)} records")
                    
                    # Delete quiz questions (users don't need to retake deleted quizzes)
                    questions_delete = self.client.table('questions')\
                        .delete()\
                        .eq('quiz_id', quiz_id)\
                        .execute()
                    print(f"Deleted {len(questions_delete.data)} questions")
                    
                    success = len(quiz_update.data) > 0
                    
                except Exception as soft_delete_error:
                    print(f"Soft delete failed, proceeding with hard delete: {soft_delete_error}")
                    # If soft delete fails, do hard delete but preserve attempts
                    success = self._hard_delete_quiz_preserve_history(quiz_id)
            else:
                print("No attempts found - safe to completely delete quiz")
                # No attempts exist, safe to delete everything
                success = self._hard_delete_quiz_complete(quiz_id)
            
            print(f"Quiz deletion {'successful' if success else 'failed'}")
            if attempt_count > 0:
                print("✅ User's study history and streaks have been preserved!")
            return success
            
        except Exception as e:
            print(f"ERROR deleting quiz: {e}")
            print(f"Error type: {type(e).__name__}")
            return False
    
    def _hard_delete_quiz_preserve_history(self, quiz_id):
        """Hard delete quiz but keep attempts for history"""
        try:
            # Delete quiz questions
            questions_delete = self.client.table('questions')\
                .delete()\
                .eq('quiz_id', quiz_id)\
                .execute()
            
            # Delete notifications
            try:
                self.client.table('notifications')\
                    .delete()\
                    .eq('quiz_id', quiz_id)\
                    .execute()
            except:
                pass
            
            # Delete the quiz (attempts remain linked by quiz_id but quiz is gone)
            quiz_delete = self.client.table('quizzes')\
                .delete()\
                .eq('id', quiz_id)\
                .execute()
            
            return len(quiz_delete.data) > 0
        except Exception as e:
            print(f"Error in hard delete with history preservation: {e}")
            return False
    
    def _hard_delete_quiz_complete(self, quiz_id):
        """Completely delete quiz and all related data (no attempts exist)"""
        try:
            # Delete questions
            self.client.table('questions')\
                .delete()\
                .eq('quiz_id', quiz_id)\
                .execute()
            
            # Delete notifications
            try:
                self.client.table('notifications')\
                    .delete()\
                    .eq('quiz_id', quiz_id)\
                    .execute()
            except:
                pass
            
            # Delete quiz
            quiz_delete = self.client.table('quizzes')\
                .delete()\
                .eq('id', quiz_id)\
                .execute()
            
            return len(quiz_delete.data) > 0
        except Exception as e:
            print(f"Error in complete quiz deletion: {e}")
            return False
    
    def submit_quiz_answers(self, user_id, quiz_id, answers):
        """Submit quiz answers and calculate score"""
        try:
            import uuid
            
            print(f"=== QUIZ SUBMISSION START ===")
            print(f"User ID: {user_id}")
            print(f"Quiz ID: {quiz_id}")
            print(f"Answers: {answers}")
            
            # Get quiz questions with correct answers
            questions_response = self.client.table('questions')\
                .select('*')\
                .eq('quiz_id', quiz_id)\
                .execute()
            
            if not questions_response.data:
                return {"success": False, "error": "Quiz questions not found"}
            
            questions = questions_response.data
            total_questions = len(questions)
            correct_answers = 0
            
            # Calculate score
            for question in questions:
                question_id = question['id']
                correct_answer = question['correct_answer']
                user_answer = answers.get(question_id)
                
                print(f"Question {question_id}: Correct={correct_answer}, User={user_answer}")
                
                if user_answer == correct_answer:
                    correct_answers += 1
            
            score = (correct_answers / total_questions) * 100 if total_questions > 0 else 0
            
            print(f"Score: {correct_answers}/{total_questions} = {score}%")
            
            # Create quiz attempt record (using only existing columns)
            from datetime import datetime
            attempt_id = str(uuid.uuid4())
            attempt_response = self.client.table('quiz_attempts').insert({
                'id': attempt_id,
                'user_id': user_id,
                'quiz_id': quiz_id,
                'score': int(score),  # Ensure it's an integer
                'attempt_date': datetime.now().isoformat()  # Use proper timestamp
            }).execute()
            
            # Store individual answers (using only existing columns)
            answer_records = []
            for question in questions:
                question_id = question['id']
                user_answer = answers.get(question_id)
                is_correct = user_answer == question['correct_answer']
                
                answer_records.append({
                    'id': str(uuid.uuid4()),
                    'attempt_id': attempt_id,
                    'question_id': question_id,
                    'user_answer': user_answer,  # Use user_answer instead of selected_answer
                    'is_correct': is_correct
                })
            
            if answer_records:
                self.client.table('quiz_answers').insert(answer_records).execute()
            
            print(f"Quiz attempt saved: {attempt_id}")
            
            # Prepare detailed results for each question
            question_results = []
            for question in questions:
                question_id = question['id']
                user_answer = answers.get(question_id)
                correct_answer = question['correct_answer']
                is_correct = user_answer == correct_answer
                
                # Convert choices back to option format for display
                choices = question.get('choices', [])
                while len(choices) < 4:
                    choices.append(f"Option {len(choices) + 1}")
                
                question_results.append({
                    'question_id': question_id,
                    'question_text': question.get('question', 'Question'),
                    'user_answer': user_answer,
                    'correct_answer': correct_answer,
                    'is_correct': is_correct,
                    'choices': {
                        'A': choices[0] if len(choices) > 0 else "Option A",
                        'B': choices[1] if len(choices) > 1 else "Option B", 
                        'C': choices[2] if len(choices) > 2 else "Option C",
                        'D': choices[3] if len(choices) > 3 else "Option D"
                    }
                })
            
            return {
                "success": True,
                "correct_answers": correct_answers,
                "total_questions": total_questions,
                "score": score,
                "attempt_id": attempt_id,
                "detailed_results": question_results
            }
            
        except Exception as e:
            print(f"Error submitting quiz answers: {e}")
            return {"success": False, "error": str(e)}
    
    def get_user_quiz_history(self, user_id):
        """Get all quiz attempts for a user with quiz details"""
        try:
            # Get quiz attempts with quiz information
            attempts_response = self.client.table('quiz_attempts')\
                .select('*, quizzes!inner(id, title, note_id)')\
                .eq('user_id', user_id)\
                .order('attempt_date', desc=True)\
                .execute()
            
            if not attempts_response.data:
                return []
            
            # Get user files to match with quiz note_ids
            user_files = self.get_user_files(user_id)
            file_map = {f['id']: f for f in user_files}
            
            # Enhance attempts with file information
            history = []
            for attempt in attempts_response.data:
                quiz_info = attempt.get('quizzes', {})
                file_id = quiz_info.get('note_id')
                file_info = file_map.get(file_id, {})
                
                history.append({
                    'attempt_id': attempt['id'],
                    'quiz_id': attempt['quiz_id'],
                    'quiz_title': quiz_info.get('title', 'Unknown Quiz'),
                    'file_name': file_info.get('name', 'Unknown File'),
                    'file_type': file_info.get('type', 'unknown'),
                    'score': attempt['score'],
                    'attempt_date': attempt['attempt_date'],
                    'formatted_date': self.format_date(attempt['attempt_date'])
                })
            
            return history
            
        except Exception as e:
            print(f"Error getting user quiz history: {e}")
            return []
    
    def get_attempt_details(self, attempt_id, user_id):
        """Get detailed results for a specific quiz attempt"""
        try:
            # Get the attempt
            attempt_response = self.client.table('quiz_attempts')\
                .select('*, quizzes!inner(id, title)')\
                .eq('id', attempt_id)\
                .eq('user_id', user_id)\
                .single()\
                .execute()
            
            if not attempt_response.data:
                return None
            
            attempt = attempt_response.data
            quiz_id = attempt['quiz_id']
            
            # Get all answers for this attempt
            answers_response = self.client.table('quiz_answers')\
                .select('*, questions!inner(id, question, choices, correct_answer)')\
                .eq('attempt_id', attempt_id)\
                .execute()
            
            # Format the detailed results
            question_results = []
            for answer in answers_response.data:
                question = answer.get('questions', {})
                choices = question.get('choices', [])
                
                # Ensure we have 4 choices
                while len(choices) < 4:
                    choices.append(f"Option {len(choices) + 1}")
                
                question_results.append({
                    'question_text': question.get('question', 'Question'),
                    'user_answer': answer.get('user_answer'),
                    'correct_answer': question.get('correct_answer'),
                    'is_correct': answer.get('is_correct', False),
                    'choices': {
                        'A': choices[0] if len(choices) > 0 else "Option A",
                        'B': choices[1] if len(choices) > 1 else "Option B",
                        'C': choices[2] if len(choices) > 2 else "Option C",
                        'D': choices[3] if len(choices) > 3 else "Option D"
                    }
                })
            
            return {
                'attempt': attempt,
                'quiz_title': attempt.get('quizzes', {}).get('title', 'Unknown Quiz'),
                'question_results': question_results
            }
            
        except Exception as e:
            print(f"Error getting attempt details: {e}")
            return None
    
    def format_date(self, date_string):
        """Format date for display"""
        try:
            from datetime import datetime
            if isinstance(date_string, str):
                dt = datetime.fromisoformat(date_string.replace('Z', '+00:00'))
                return dt.strftime('%B %d, %Y at %I:%M %p')
            return 'Unknown date'
        except:
            return 'Unknown date'
    
    def get_user_statistics(self, user_id):
        """Get comprehensive statistics for a user"""
        try:
            # Get all quiz attempts
            attempts_response = self.client.table('quiz_attempts')\
                .select('*, quizzes!inner(title, note_id)')\
                .eq('user_id', user_id)\
                .order('attempt_date', desc=True)\
                .execute()
            
            attempts = attempts_response.data
            
            if not attempts:
                return {
                    'total_attempts': 0,
                    'total_quizzes': 0,
                    'average_score': 0,
                    'best_score': 0,
                    'worst_score': 0,
                    'total_questions_answered': 0,
                    'total_correct_answers': 0,
                    'accuracy_rate': 0,
                    'recent_attempts': [],
                    'score_distribution': {'90-100': 0, '80-89': 0, '70-79': 0, '60-69': 0, '0-59': 0},
                    'file_type_stats': {},
                    'monthly_progress': []
                }
            
            # Basic stats
            total_attempts = len(attempts)
            scores = [attempt['score'] for attempt in attempts]
            average_score = sum(scores) / len(scores) if scores else 0
            best_score = max(scores) if scores else 0
            worst_score = min(scores) if scores else 0
            
            # Get unique quizzes taken
            unique_quiz_ids = set(attempt['quiz_id'] for attempt in attempts)
            total_quizzes = len(unique_quiz_ids)
            
            # Get detailed answer stats
            total_questions_answered = 0
            total_correct_answers = 0
            
            for attempt in attempts:
                # Get answers for this attempt
                answers_response = self.client.table('quiz_answers')\
                    .select('is_correct')\
                    .eq('attempt_id', attempt['id'])\
                    .execute()
                
                answers = answers_response.data
                total_questions_answered += len(answers)
                total_correct_answers += sum(1 for answer in answers if answer.get('is_correct'))
            
            accuracy_rate = (total_correct_answers / total_questions_answered * 100) if total_questions_answered > 0 else 0
            
            # Score distribution
            score_distribution = {'90-100': 0, '80-89': 0, '70-79': 0, '60-69': 0, '0-59': 0}
            for score in scores:
                if score >= 90:
                    score_distribution['90-100'] += 1
                elif score >= 80:
                    score_distribution['80-89'] += 1
                elif score >= 70:
                    score_distribution['70-79'] += 1
                elif score >= 60:
                    score_distribution['60-69'] += 1
                else:
                    score_distribution['0-59'] += 1
            
            # File type statistics
            user_files = self.get_user_files(user_id)
            file_map = {f['id']: f for f in user_files}
            file_type_stats = {}
            
            for attempt in attempts:
                quiz_info = attempt.get('quizzes', {})
                file_id = quiz_info.get('note_id')
                file_info = file_map.get(file_id, {})
                file_type = file_info.get('type', 'unknown')
                
                if file_type not in file_type_stats:
                    file_type_stats[file_type] = {
                        'attempts': 0,
                        'total_score': 0,
                        'best_score': 0,
                        'average_score': 0
                    }
                
                file_type_stats[file_type]['attempts'] += 1
                file_type_stats[file_type]['total_score'] += attempt['score']
                file_type_stats[file_type]['best_score'] = max(file_type_stats[file_type]['best_score'], attempt['score'])
            
            # Calculate averages for file types
            for file_type in file_type_stats:
                stats = file_type_stats[file_type]
                stats['average_score'] = stats['total_score'] / stats['attempts'] if stats['attempts'] > 0 else 0
            
            # Monthly progress (last 6 months)
            from datetime import datetime, timedelta
            import calendar
            
            monthly_progress = []
            current_date = datetime.now()
            
            for i in range(6):
                month_start = current_date.replace(day=1) - timedelta(days=30*i)
                month_end = month_start + timedelta(days=32)
                month_end = month_end.replace(day=1) - timedelta(days=1)
                
                month_attempts = [
                    attempt for attempt in attempts
                    if attempt.get('attempt_date') and 
                    month_start.strftime('%Y-%m') in attempt['attempt_date']
                ]
                
                month_scores = [attempt['score'] for attempt in month_attempts]
                avg_score = sum(month_scores) / len(month_scores) if month_scores else 0
                
                monthly_progress.append({
                    'month': calendar.month_name[month_start.month],
                    'year': month_start.year,
                    'attempts': len(month_attempts),
                    'average_score': round(avg_score, 1)
                })
            
            monthly_progress.reverse()  # Show oldest to newest
            
            return {
                'total_attempts': total_attempts,
                'total_quizzes': total_quizzes,
                'average_score': round(average_score, 1),
                'best_score': best_score,
                'worst_score': worst_score,
                'total_questions_answered': total_questions_answered,
                'total_correct_answers': total_correct_answers,
                'accuracy_rate': round(accuracy_rate, 1),
                'recent_attempts': attempts[:5],  # Last 5 attempts
                'score_distribution': score_distribution,
                'file_type_stats': file_type_stats,
                'monthly_progress': monthly_progress
            }
            
        except Exception as e:
            print(f"Error getting user statistics: {e}")
            return {
                'total_attempts': 0,
                'total_quizzes': 0,
                'average_score': 0,
                'best_score': 0,
                'worst_score': 0,
                'total_questions_answered': 0,
                'total_correct_answers': 0,
                'accuracy_rate': 0,
                'recent_attempts': [],
                'score_distribution': {'90-100': 0, '80-89': 0, '70-79': 0, '60-69': 0, '0-59': 0},
                'file_type_stats': {},
                'monthly_progress': []
            }
    
    # Notification Methods
    def create_notifications_table(self):
        """Create the notifications table if it doesn't exist"""
        try:
            # This would typically be done via Supabase dashboard or SQL editor
            # But we can check if the table exists and create it programmatically
            print("Creating notifications table...")
            print("Please run the SQL script in notifications_schema.sql in your Supabase SQL editor")
            print("This will create the notifications table with proper RLS policies")
            return {"success": True, "message": "Check notifications_schema.sql for table creation script"}
        except Exception as e:
            print(f"Error with notifications table setup: {e}")
            return {"success": False, "error": str(e)}
    
    def create_notification(self, user_id, title, message, notification_type, quiz_id=None):
        """Create a new notification for a user"""
        try:
            print(f"=== CREATING NOTIFICATION ===")
            print(f"User ID: {user_id}")
            print(f"Title: {title}")
            print(f"Message: {message}")
            print(f"Type: {notification_type}")
            print(f"Quiz ID: {quiz_id}")
            
            # Check if notifications table exists
            if not self.client:
                print("No database client available")
                return {"success": False, "error": "Database not connected"}
            
            import uuid
            from datetime import datetime
            
            notification_data = {
                'id': str(uuid.uuid4()),
                'user_id': user_id,
                'title': title,
                'message': message,
                'type': notification_type,
                'quiz_id': quiz_id,
                'is_read': False,
                'created_at': datetime.utcnow().isoformat()
            }
            
            print(f"Attempting to insert notification: {notification_data}")
            response = self.client.table('notifications').insert(notification_data).execute()
            print(f"Notification created successfully: {response.data}")
            return {"success": True, "notification_id": notification_data['id']}
            
        except Exception as e:
            print(f"ERROR creating notification: {e}")
            print(f"Error type: {type(e).__name__}")
            # Continue without notification - don't break quiz generation
            return {"success": False, "error": str(e)}
    
    def get_user_notifications(self, user_id, limit=20):
        """Get notifications for a user"""
        try:
            print(f"=== GETTING NOTIFICATIONS FOR USER: {user_id} ===")
            
            if not self.client:
                print("No database client available")
                return []
            
            response = self.client.table('notifications')\
                .select('*')\
                .eq('user_id', user_id)\
                .order('created_at', desc=True)\
                .limit(limit)\
                .execute()
            
            print(f"Found {len(response.data)} notifications")
            return response.data
            
        except Exception as e:
            print(f"ERROR getting notifications: {e}")
            print(f"Error type: {type(e).__name__}")
            return []
    
    def mark_notification_read(self, notification_id, user_id):
        """Mark a notification as read"""
        try:
            response = self.client.table('notifications')\
                .update({'is_read': True})\
                .eq('id', notification_id)\
                .eq('user_id', user_id)\
                .execute()
            
            return {"success": True}
            
        except Exception as e:
            print(f"Error marking notification as read: {e}")
            return {"success": False, "error": str(e)}
    
    def mark_all_notifications_read(self, user_id):
        """Mark all notifications as read for a user"""
        try:
            response = self.client.table('notifications')\
                .update({'is_read': True})\
                .eq('user_id', user_id)\
                .eq('is_read', False)\
                .execute()
            
            return {"success": True}
            
        except Exception as e:
            print(f"Error marking all notifications as read: {e}")
            return {"success": False, "error": str(e)}
    
    def get_unread_notification_count(self, user_id):
        """Get count of unread notifications"""
        try:
            response = self.client.table('notifications')\
                .select('id')\
                .eq('user_id', user_id)\
                .eq('is_read', False)\
                .execute()
            
            return len(response.data)
            
        except Exception as e:
            print(f"Error getting unread notification count: {e}")
            return 0

# Initialize database service
db = DatabaseService()