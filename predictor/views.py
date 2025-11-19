from django.shortcuts import render, redirect
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from .models import Profile
from django.contrib.auth.decorators import login_required
from django.core.files.storage import FileSystemStorage
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
import pandas as pd
import joblib
from django.conf import settings
# import pickle
import os

MODEL_PATH = os.path.join(settings.BASE_DIR, "trained_model.pkl")
model = joblib.load(MODEL_PATH)

# Map numeric predictions to readable disease names
DISEASE_MAP = {
    0: "Healthy",
    1: "Diabetes",
    2: "Cardiovascular Disease",
    3: "Chronic Kidney Disease",
    4: "COPD",
}

PREVENTIVE_MEASURES = {
    "Healthy": "Maintain a balanced diet and regular exercise.",
    "Diabetes": "Control blood sugar levels, reduce sugar intake, and monitor regularly.",
    "Cardiovascular Disease": "Eat heart-healthy foods, avoid smoking, and manage stress.",
    "Chronic Kidney Disease": "Limit salt intake and stay hydrated. Avoid overuse of painkillers.",
    "COPD": "Avoid smoking and exposure to air pollutants. Engage in breathing exercises.",
}


@api_view(['GET'])
def test_api(request):
    return Response({"message": "Django backend is running successfully!"})

# ------------------ Frontend Page Views ------------------
def home(request):
    return render(request, 'predictor/index.html')

def about(request):
    return render(request, 'predictor/about.html')

def contact(request):
    return render(request, 'predictor/contact.html')

@login_required(login_url='login')
def dashboard(request):
    if not request.user.is_authenticated:
        return redirect('login')  # Redirect if not logged in
    return render(request, 'predictor/dashboard.html')

@login_required(login_url='login')
def profile(request):
    user = request.user
    profile = user.profile

    if request.method == 'POST':
        # Update user fields
        user.username = request.POST.get('username')
        user.email = request.POST.get('email')
        user.save()

        # Update profile fields
        profile.age = request.POST.get('age')
        profile.gender = request.POST.get('gender')
        profile.blood_group = request.POST.get('blood_group')
        profile.phone = request.POST.get('phone')
        profile.save()

        messages.success(request, "Profile updated successfully.")
        return redirect('profile')

    context = {'user': user, 'profile': profile}
    return render(request, 'predictor/profile.html', context)

def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = User.objects.get(email=email)
            # Generate token and UID
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            reset_link = request.build_absolute_uri(
                f"/reset-password/{uid}/{token}/"
            )

            # Send email with reset link
            subject = "Password Reset Request"
            message = render_to_string('predictor/password_reset_email.html', {
                'user': user,
                'reset_link': reset_link,
            })
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email])

            messages.success(request, f"Password reset instructions have been sent to {email}.")
        except User.DoesNotExist:
            messages.error(request, "No user found with that email address.")
        return redirect('forgot_password')
    return render(request, 'predictor/forgot.html')


def reset_password(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (User.DoesNotExist, ValueError, TypeError, OverflowError):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if request.method == 'POST':
            password = request.POST.get('password')
            confirm_password = request.POST.get('confirm_password')
            if password and password == confirm_password:
                user.set_password(password)
                user.save()
                messages.success(request, 'Your password has been reset successfully.')
                return redirect('login')
            else:
                messages.error(request, 'Passwords do not match.')
        return render(request, 'predictor/reset_password.html', {'uidb64': uidb64, 'token': token})
    else:
        messages.error(request, 'The reset link is invalid or has expired.')
        return redirect('forgot_password')


def upload(request):
    print(">>> Upload view called with method:", request.method)

    if request.method == "POST":
        dna_file = request.FILES.get("dnaFile")
        clinical_file = request.FILES.get("clinicalFile")

        if not dna_file or not clinical_file:
            return render(request, "predictor/upload.html", {
                "error": "Please upload both DNA and clinical files."
            })

        try:
            fs = FileSystemStorage(location=settings.MEDIA_ROOT)
            dna_path = fs.save(dna_file.name, dna_file)
            clinical_path = fs.save(clinical_file.name, clinical_file)

            dna_df = pd.read_csv(fs.path(dna_path))
            clinical_df = pd.read_csv(fs.path(clinical_path))
            print(">>> CSVs loaded successfully")

            # Normalize sample_id to avoid merge mismatch
            clinical_df['sample_id'] = clinical_df['sample_id'].astype(str).str.strip().str.upper()
            dna_df['sample_id'] = dna_df['sample_id'].astype(str).str.strip().str.upper()

            # Merge datasets
            merged_df = pd.merge(dna_df, clinical_df, on='sample_id', how='inner')

            # Check if merge produced any rows
            if merged_df.empty:
                return render(request, "predictor/upload.html", {
                    "error": "No matching sample_id found in both DNA and clinical files. Please check your CSVs."
                })

            # Drop unnecessary columns
            merged_df = merged_df.drop(columns=['sample_id', 'disease_label', 'disease_binary'], errors='ignore')

            # Select numeric features
            X = merged_df.select_dtypes(include=['float64', 'int64'])

            # Check if numeric data exists
            if X.empty:
                return render(request, "predictor/upload.html", {
                    "error": "No numeric columns found in merged data. Please check your CSV files."
                })

            # Align with model’s training features safely
            expected_features = getattr(model, "feature_names_in_", X.columns)
            X = X.reindex(columns=expected_features, fill_value=0)

            print(">>> Running prediction...")
            y_pred = model.predict(X)

            disease = DISEASE_MAP.get(int(y_pred[0]), "Unknown")
            risk = "High" if disease != "Healthy" else "Low"
            recommendation = PREVENTIVE_MEASURES.get(disease, "No advice available.")

            # Save result in session
            request.session['result'] = {
                "summary": f"The model predicts that this patient is likely to have **{disease}**.",
                "riskLevel": risk,
                "conditions": [disease],
                "recommendation": recommendation
            }

            print(">>> Prediction complete:", disease)
            return redirect('report')

        except Exception as e:
            print(">>> ERROR during upload:", e)
            return render(request, "predictor/upload.html", {"error": str(e)})

    print(">>> Returning upload page for GET request")
    return render(request, "predictor/upload.html")



def report(request):
    result = request.session.get('result', None)
    if not result:
        return redirect('upload')

    return render(request, 'predictor/report.html', {'result': result})

# ------------------ Authentication Views ------------------
def register(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        confirm_password = request.POST['confirm_password']
        age = request.POST.get('age')
        gender = request.POST.get('gender')
        blood_group = request.POST.get('blood_group')
        phone_number = request.POST.get('phone_number')

        if password != confirm_password:
            messages.error(request, "Passwords do not match!")
            return redirect('register')

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists!")
            return redirect('register')

        user = User.objects.create_user(username=username, email=email, password=password)
        user.save()

        # Create related profile
        Profile.objects.create(
            user=user,
            age=age if age else None,
            gender=gender,
            blood_group=blood_group,
            phone_number=phone_number
        )

        messages.success(request, "Registration successful! Please login.")
        return redirect('prediction/login.html')

    return render(request, 'predictor/register.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)  # This stores the user session
            return redirect('dashboard')  # Redirect to dashboard
        else:
            messages.error(request, "Invalid username or password.")
            return render(request, 'predictor/login.html')
    return render(request, 'predictor/login.html')

def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('home')
