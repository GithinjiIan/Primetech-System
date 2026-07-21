from locust import HttpUser, task, between, events
import random
from bs4 import BeautifulSoup
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AnonymousUser(HttpUser):
    """Simulates anonymous/unauthenticated users browsing the platform."""
    wait_time = between(2, 5)
    
    @task(5)
    def view_homepage(self):
        """Browse the homepage."""
        self.client.get("/")
    
    @task(3)
    def view_about(self):
        """View about page."""
        self.client.get("/about/")
    
    @task(2)
    def view_courses(self):
        """Browse available courses."""
        self.client.get("/courses/")
    
    @task(1)
    def view_contact(self):
        """View contact page."""
        self.client.get("/contact/")
    
    @task(1)
    def submit_contact_form(self):
        page = self.client.get("/contact/")
        soup = BeautifulSoup(page.text, 'html.parser')
        token = soup.find('input', {'name': 'csrfmiddlewaretoken'})
        self.client.post("/contact/", {
            "csrfmiddlewaretoken": token.get('value', '') if token else '',
            "name": "Test User",
            "email": f"test{random.randint(1000, 9999)}@example.com",
            "message": "I'm interested in your courses"
        })
    
    @task(2)
    def view_leaderboard(self):
        """View public leaderboard."""
        self.client.get("/leaderboard/")
    
    @task(1)
    def view_partnership(self):
        """View partnership page."""
        self.client.get("/partnership/")


class StudentUser(HttpUser):
    """Simulates authenticated student users."""
    wait_time = between(1, 3)
    
    def on_start(self):
        """Login when student user starts."""
        # Fetch login page to get CSRF token
        login_page = self.client.get("/accounts/login/")
        
        # Extract CSRF token from HTML
        try:
            soup = BeautifulSoup(login_page.text, 'html.parser')
            csrf_token = soup.find('input', {'name': 'csrfmiddlewaretoken'})
            if csrf_token:
                token = csrf_token.get('value', '')
            else:
                token = login_page.cookies.get('csrftoken', '')
        except:
            token = login_page.cookies.get('csrftoken', '')
        
        # Login with test credentials (adjust these based on your test user)
        response = self.client.post("/accounts/login/", {
            "username": f"student{random.randint(1, 100)}",
            "password": "testpass123",
            "csrfmiddlewaretoken": token
        }, headers={"X-CSRFToken": token})

        # Accept 200 (OK) or 302 (redirect to dashboard) as success
        if response.status_code not in (200, 302):
            snippet = (response.text or "")[:400].replace('\n', ' ')
            logger.warning(
                "Login failed: status=%s url=%s snippet=%s",
                response.status_code,
                getattr(response, 'url', 'N/A'),
                snippet,
            )
    
    @task(5)
    def view_student_dashboard(self):
        """View student dashboard."""
        self.client.get("/student/dashboard/")
    
    @task(4)
    def view_my_courses(self):
        """View enrolled courses."""
        self.client.get("/student/my_courses/")
    
    @task(3)
    def view_course_materials(self):
        """View course materials."""
        course_id = random.randint(1, 10)
        self.client.get(f"/student/course/{course_id}/materials/")
    
    @task(2)
    def view_material_detail(self):
        """View specific course material."""
        course_id = random.randint(1, 10)
        material_id = random.randint(1, 5)
        self.client.get(f"/student/course/{course_id}/material/{material_id}/")
    
    @task(2)
    def view_sessions(self):
        """View class sessions."""
        self.client.get("/student/sessions/")
    
    @task(2)
    def view_submissions(self):
        """View assignment submissions."""
        self.client.get("/student/submissions/")
    
    @task(1)
    def view_profile(self):
        """View student profile."""
        self.client.get("/student/profile/")
    
    @task(1)
    def view_notifications(self):
        """View notifications."""
        self.client.get("/student/notifications/")
    
    @task(2)
    def view_leaderboard(self):
        """View leaderboard."""
        self.client.get("/leaderboard/")
    
    def _get_csrf_token_from_page(self, response):
        """Extract CSRF token from an HTML page or response cookies."""
        try:
            soup = BeautifulSoup(response.text, 'html.parser')
            token_input = soup.find('input', {'name': 'csrfmiddlewaretoken'})
            if token_input and token_input.get('value'):
                return token_input.get('value')
        except Exception:
            pass
        return response.cookies.get('csrftoken', '')

    @task(1)
    def ping_activity(self):
        page = self.client.get("/leaderboard/")
        token = self._get_csrf_token_from_page(page)
        self.client.post(
            "/leaderboard/ping/",
            {"csrfmiddlewaretoken": token},
            headers={"X-CSRFToken": token}
        )
    
    @task(1)
    def apply_course(self):
        course_id = random.randint(1, 10)
        # Fetch course page to get CSRF token
        page = self.client.get(f"/courses/{course_id}/")
        soup = BeautifulSoup(page.text, 'html.parser')
        token = soup.find('input', {'name': 'csrfmiddlewaretoken'})
    
        self.client.post(f"/courses/{course_id}/apply/", {
            "csrfmiddlewaretoken": token.get('value', '') if token else '',
        })


class StaffUser(HttpUser):
    """Simulates authenticated staff/teacher users."""
    wait_time = between(1, 4)
    
    def on_start(self):
        """Login when staff user starts."""
        # Fetch login page to get CSRF token
        login_page = self.client.get("/accounts/login/")
        
        try:
            soup = BeautifulSoup(login_page.text, 'html.parser')
            csrf_token = soup.find('input', {'name': 'csrfmiddlewaretoken'})
            if csrf_token:
                token = csrf_token.get('value', '')
            else:
                token = login_page.cookies.get('csrftoken', '')
        except:
            token = login_page.cookies.get('csrftoken', '')
        
        # Login with staff credentials
        response = self.client.post("/accounts/login/", {
            "username": "staff1",
            "password": "staffpass123",
            "csrfmiddlewaretoken": token
        }, headers={"X-CSRFToken": token})

        # Accept 200 (OK) or 302 (redirect to dashboard) as success
        if response.status_code not in (200, 302):
            snippet = (response.text or "")[:400].replace('\n', ' ')
            logger.warning(
                "Staff login failed: status=%s url=%s snippet=%s",
                response.status_code,
                getattr(response, 'url', 'N/A'),
                snippet,
            )
    
    @task(5)
    def view_staff_dashboard(self):
        """View staff dashboard."""
        self.client.get("/staff/dashboard/")
    
    @task(3)
    def view_course_allocation(self):
        """View course allocation."""
        self.client.get("/staff/course_allocation/")
    
    @task(3)
    def view_courses_setup(self):
        """View courses setup."""
        self.client.get("/staff/courses_setup/")
    
    @task(2)
    def view_roll_call(self):
        """View students roll call."""
        self.client.get("/staff/students_rollcall/")
    
    @task(2)
    def view_class_sessions(self):
        """View class sessions."""
        self.client.get("/staff/class_sessions/")
    
    @task(2)
    def view_assignments(self):
        """View assignments."""
        self.client.get("/staff/assignments/")
    
    @task(1)
    def view_submissions(self):
        """View student submissions."""
        self.client.get("/staff/submissions/")