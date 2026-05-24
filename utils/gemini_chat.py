"""Smart rule-based assistant for Student Management System."""
import logging
import re
from utils.dotenv_path import get_dotenv_abspath

log = logging.getLogger(__name__)


def dotenv_file():
    return get_dotenv_abspath()


def get_gemini_api_key() -> str:
    return "local"


def generate_reply(user_message: str, history=None) -> str:
    msg = user_message.lower().strip()
    msg = re.sub(r'[^\w\s]', ' ', msg)

    def has(words):
        return any(w in msg for w in words)

    # ── Greetings ──────────────────────────────────────────
    if has(["hello", "hi", "hey", "hii", "helo", "namaste", "sup", "good morning", "good evening", "good afternoon"]):
        return (
            "Hello! 👋 I'm your Study Assistant.\n\n"
            "I can help you with:\n"
            "• Using this platform (dashboard, assignments, grades, etc.)\n"
            "• Study tips and exam preparation\n"
            "• Time management and motivation\n\n"
            "What would you like to know?"
        )

    # ── Login / Register ────────────────────────────────────
    if has(["login", "register", "sign in", "sign up", "password", "account", "logout", "log out"]):
        return (
            "🔐 Account Help:\n\n"
            "• Login: Go to the Login page, enter your username, password, and select your role (Student/Teacher)\n"
            "• Register: Click 'Register' on the login page, fill in your details and select your role\n"
            "• Logout: Click the Logout button in the top navigation bar\n"
            "• Forgot password: Use the 'Forgot Password' link on the login page\n\n"
            "Default password for new students added by teacher is: 123456"
        )

    # ── Dashboard ───────────────────────────────────────────
    if has(["dashboard", "home", "main page", "overview", "stats", "statistics"]):
        return (
            "📊 Dashboard Guide:\n\n"
            "Your dashboard shows:\n"
            "• Total courses enrolled\n"
            "• Pending and graded assignments\n"
            "• Recent notifications\n"
            "• Quick links to all features\n\n"
            "Students and teachers have separate dashboards with role-specific features."
        )

    # ── Assignments ─────────────────────────────────────────
    if has(["assignment", "homework", "task", "submit", "submission", "deadline", "due date", "due", "upload"]):
        return (
            "📝 Assignment Help:\n\n"
            "As a Student:\n"
            "• View all assignments in the 'Assignments' section\n"
            "• Click 'Submit' on any assignment to upload your file\n"
            "• Supported file types: PDF, DOC, images, etc.\n"
            "• Check submission status — Submitted / Pending / Graded\n"
            "• Overdue assignments are marked in red\n\n"
            "As a Teacher:\n"
            "• Create assignments with title, course, due date, and optional attachment\n"
            "• View all student submissions in your dashboard\n"
            "• Filter submissions by student name or assignment"
        )

    # ── Grades ──────────────────────────────────────────────
    if has(["grade", "marks", "score", "result", "gpa", "percentage", "graded", "feedback", "gradebook"]):
        return (
            "📊 Grades Help:\n\n"
            "As a Student:\n"
            "• View your grades in the 'Grades' section\n"
            "• See feedback from your teacher on each submission\n"
            "• Check your average grade in Student Analytics\n\n"
            "As a Teacher:\n"
            "• Go to 'Grades' to see pending and graded submissions\n"
            "• Enter a score (0-100) and feedback for each submission\n"
            "• View the full Gradebook for all students across assignments"
        )

    # ── Attendance ──────────────────────────────────────────
    if has(["attendance", "present", "absent", "bunk", "leave", "attendance rate"]):
        return (
            "✅ Attendance Help:\n\n"
            "As a Student:\n"
            "• View your attendance records in your dashboard\n"
            "• See which classes you were present or absent\n"
            "• Maintain above 75% attendance to stay in good standing\n\n"
            "As a Teacher:\n"
            "• Mark attendance from your dashboard\n"
            "• Select student, course, and status (Present/Absent)\n"
            "• Edit or delete attendance records anytime"
        )

    # ── Courses ─────────────────────────────────────────────
    if has(["course", "subject", "class", "enroll", "syllabus", "add course"]):
        return (
            "📚 Courses Help:\n\n"
            "As a Student:\n"
            "• View all available courses in the 'Courses' section\n"
            "• See which teacher teaches each course\n\n"
            "As a Teacher:\n"
            "• Add new courses from the Courses section\n"
            "• Your courses appear in assignments and attendance sections automatically"
        )

    # ── Notifications ───────────────────────────────────────
    if has(["notification", "notify", "alert", "message", "inbox", "announcement"]):
        return (
            "🔔 Notifications Help:\n\n"
            "• View all notifications in the 'Notifications' section\n"
            "• You get notified when: a new assignment is posted, your submission is graded, teacher sends an announcement\n"
            "• Teachers can send notifications to all students from the Notifications section"
        )

    # ── Messages ────────────────────────────────────────────
    if has(["message", "chat", "send message", "contact teacher", "contact student", "messaging"]):
        return (
            "💬 Messages Help:\n\n"
            "• Go to the 'Messages' section to send and receive messages\n"
            "• Students can message their teachers directly\n"
            "• Teachers can message individual students\n"
            "• View inbox (received) and sent messages separately"
        )

    # ── Analytics ───────────────────────────────────────────
    if has(["analytics", "analysis", "performance", "progress", "report", "insight", "trend"]):
        return (
            "📈 Analytics Help:\n\n"
            "As a Student:\n"
            "• Go to 'My Analytics' to see your performance\n"
            "• View grade trends, attendance rate, and completion rate\n"
            "• Track your improvement over time\n\n"
            "As a Teacher:\n"
            "• Go to 'Analytics' for class-wide performance data\n"
            "• See grade distribution, course stats, and recent activity\n"
            "• Advanced Analytics shows course-wise comparisons"
        )

    # ── Resources ───────────────────────────────────────────
    if has(["resource", "material", "file", "download", "upload resource", "study material"]):
        return (
            "📁 Resources Help:\n\n"
            "• Teachers can upload study materials in the 'Resources' section\n"
            "• Students can download all uploaded resources\n"
            "• Resources are organized by course\n"
            "• Supported: PDFs, documents, images, and more"
        )

    # ── Schedule / Calendar ─────────────────────────────────
    if has(["schedule", "calendar", "event", "timetable", "plan", "upcoming"]):
        return (
            "📅 Schedule Help:\n\n"
            "• Teachers can add events in the 'Schedule' section\n"
            "• Add event title, description, date, time, and linked course\n"
            "• Students can view upcoming events and class schedules\n"
            "• Use this to plan your study time around scheduled events"
        )

    # ── Planner ─────────────────────────────────────────────
    if has(["planner", "study plan", "task", "to do", "todo", "study task", "complete task"]):
        return (
            "📋 Study Planner Help:\n\n"
            "• Go to 'Study Planner' in your dashboard\n"
            "• Add study tasks with title, description, due date, priority, and course\n"
            "• Mark tasks as complete when done\n"
            "• Prioritize tasks as High, Medium, or Low\n"
            "• Great for managing your study schedule!"
        )

    # ── Achievements ────────────────────────────────────────
    if has(["achievement", "badge", "award", "reward", "trophy", "milestone"]):
        return (
            "🏆 Achievements Help:\n\n"
            "Earn achievements by:\n"
            "• Straight A Student — Maintain A average (90%+)\n"
            "• Honor Roll — Maintain B+ average (80%+)\n"
            "• Assignment Master — Complete 10+ assignments\n"
            "• Perfect Attendance — Attend 20+ classes\n"
            "• Study Champion — Complete 5+ study tasks\n\n"
            "View your achievements in the 'Achievements' section!"
        )

    # ── Notes ───────────────────────────────────────────────
    if has(["note", "notes", "personal note", "my notes", "write note"]):
        return (
            "📓 Notes Help:\n\n"
            "• Go to 'My Notes' section in your dashboard\n"
            "• Create personal study notes with title, content, course, and tags\n"
            "• Edit or update notes anytime\n"
            "• Organize notes by course for easy revision"
        )

    # ── Profile / Settings ──────────────────────────────────
    if has(["profile", "setting", "account", "2fa", "two factor", "security", "edit profile"]):
        return (
            "⚙️ Profile & Security:\n\n"
            "• Update your profile settings from the navigation menu\n"
            "• Enable Two-Factor Authentication (2FA) for extra security\n"
            "• Use 'Setup 2FA' option to scan QR code with an authenticator app\n"
            "• Change your password anytime from account settings"
        )

    # ── Export ──────────────────────────────────────────────
    if has(["export", "download data", "data export", "json", "backup"]):
        return (
            "💾 Data Export:\n\n"
            "• Teachers can export all data (courses, assignments, grades, attendance) as a JSON file\n"
            "• Click 'Export Data' button in your dashboard\n"
            "• Useful for backups and offline analysis"
        )

    # ── Search ──────────────────────────────────────────────
    if has(["search", "find", "look for", "lookup"]):
        return (
            "🔍 Search Help:\n\n"
            "• Use the Search feature to find students, assignments, courses, and messages\n"
            "• Filter results by type: All, Students, Assignments, Courses, Messages\n"
            "• Search is available from the navigation bar"
        )

    # ── Exam tips ───────────────────────────────────────────
    if has(["exam", "test", "pass", "fail", "prepare", "preparation", "pariksha", "score high", "top", "rank", "how to pass"]):
        return (
            "📝 Exam Preparation Tips:\n\n"
            "1. Start revision at least 1 week before the exam\n"
            "2. Focus on previous year questions and important topics\n"
            "3. Make short notes and mind maps for quick revision\n"
            "4. Get 7-8 hours of sleep before the exam\n"
            "5. Practice time management during the paper\n"
            "6. Stay calm — panicking wastes time!\n"
            "7. Use the Study Planner on this platform to organize your prep"
        )

    # ── Study tips ──────────────────────────────────────────
    if has(["study", "padhai", "padhna", "learn", "learning", "how to study", "study well", "study tips"]):
        return (
            "📚 Study Tips:\n\n"
            "1. Use Pomodoro — 25 min study, 5 min break\n"
            "2. Review notes within 24 hours of class\n"
            "3. Teach concepts to someone else\n"
            "4. Stay consistent — daily beats cramming\n"
            "5. Use this platform's Study Planner for organization\n"
            "6. Check your Analytics to track weak areas\n"
            "7. Download resources uploaded by your teacher"
        )

    # ── Motivation ──────────────────────────────────────────
    if has(["motivat", "tired", "stress", "anxious", "demotivat", "give up", "cant do", "can t do", "hard", "difficult", "tough", "struggling"]):
        return (
            "💪 Stay Strong!\n\n"
            "• Every expert was once a beginner\n"
            "• Small consistent efforts lead to big results\n"
            "• Take a short break, drink water, then get back to it\n"
            "• Check your Achievements — you've already come far!\n"
            "• You've got this! 🌟"
        )

    # ── Time management ─────────────────────────────────────
    if has(["time", "time management", "routine", "productive", "productivity", "distract", "focus", "concentrate"]):
        return (
            "⏰ Time Management Tips:\n\n"
            "1. Make a daily timetable and stick to it\n"
            "2. Prioritize difficult subjects when energy is high\n"
            "3. Avoid phone distractions during study time\n"
            "4. Use weekends for revision\n"
            "5. Set small daily goals\n"
            "6. Use the Study Planner on this platform!"
        )

    # ── Thanks ──────────────────────────────────────────────
    if has(["thank", "thanks", "shukriya", "dhanyawad", "tysm", "ty", "great", "awesome", "helpful", "good bot"]):
        return "You're welcome! All the best with your studies! 😊"

    # ── Help ────────────────────────────────────────────────
    if has(["help", "support", "what can you do", "features", "options", "menu"]):
        return (
            "🤖 I can help you with:\n\n"
            "Platform Features:\n"
            "• Dashboard, Courses, Assignments, Grades\n"
            "• Attendance, Notifications, Messages\n"
            "• Analytics, Resources, Schedule\n"
            "• Study Planner, Achievements, Notes\n"
            "• Login, Register, Profile, Export\n\n"
            "Study Help:\n"
            "• Study tips and techniques\n"
            "• Exam preparation strategies\n"
            "• Time management and motivation\n\n"
            "Just ask me anything!"
        )

    # ── Default ─────────────────────────────────────────────
    return (
        "🤔 I didn't quite understand that.\n\n"
        "I can help you with platform features like:\n"
        "Assignments • Grades • Attendance • Courses\n"
        "Notifications • Messages • Analytics • Notes\n"
        "Study Planner • Achievements • Schedule\n\n"
        "Or ask me study tips, exam prep, or time management!\n"
        "Try: 'how to submit assignment' or 'study tips'"
    )