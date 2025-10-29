# SmartStudy AI - Supabase Integration Guide

## 🚀 Setup Instructions

### 1. **Get Your Supabase Credentials**

1. Go to [supabase.com](https://supabase.com) and sign in
2. Select your existing project or create a new one
3. Go to **Settings** → **API**
4. Copy these values:
   - **Project URL** (looks like: `https://xxxxx.supabase.co`)
   - **Anon Public Key** (starts with `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...`)

### 2. **Configure Environment Variables**

Edit the `.env` file in your `my-python-app` folder:

```env
# Supabase Configuration
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your_anon_public_key_here

# Flask Configuration  
SECRET_KEY=your_random_secret_key_here
FLASK_ENV=development
```

### 3. **Database Schema (Already Applied)**

Your database should already have these tables from your SQL:
- ✅ `files` - Store uploaded study materials
- ✅ `quizzes` - Generated quizzes from files  
- ✅ `questions` - Quiz questions with multiple choices
- ✅ `quiz_attempts` - User quiz sessions
- ✅ `quiz_answers` - Individual question responses

### 4. **Enable Authentication in Supabase**

1. Go to **Authentication** → **Settings**
2. Enable **Email** authentication
3. Set **Site URL** to: `http://localhost:5000`
4. Add **Redirect URLs**: `http://localhost:5000/dashboard`

### 5. **Test the Integration**

1. **Stop your Flask app** (Ctrl+C)
2. **Restart it**: `python app.py`
3. **Go to**: http://127.0.0.1:5000
4. **Create a new account** - it will use Supabase!

## 🔄 **How It Works**

### **Development Mode (No Supabase)**
- Uses mock authentication
- Shows sample data
- Perfect for testing the UI

### **Production Mode (With Supabase)**  
- Real user authentication
- Real database storage
- Personalized user data

## 📊 **Features Ready**

### ✅ **Already Working**
- User registration & login
- Protected dashboard routes
- Session management
- Personalized user stats
- Dynamic file loading
- Real-time data from database

### 🔧 **Next Steps to Implement**
- File upload to Supabase Storage
- AI quiz generation from PDFs
- Quiz taking interface
- Detailed progress analytics

## 🔒 **Security Notes**

- Environment variables keep credentials secure
- Session-based authentication
- Protected API routes
- Input validation on forms

## 🆘 **Troubleshooting**

### **"Login successful! (Development Mode)" message?**
- Supabase credentials not configured in `.env`
- Check your SUPABASE_URL and SUPABASE_KEY

### **Database connection errors?**
- Verify your Supabase project is active
- Check API keys are correct
- Ensure tables exist in your database

### **Authentication not working?**
- Check Supabase Auth settings
- Verify redirect URLs are configured
- Look at browser console for errors

---

**Ready to go live with Supabase? Just update your `.env` file!** 🚀