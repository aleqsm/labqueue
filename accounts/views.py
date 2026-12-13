from django.shortcuts import render

from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import StudentSignUpForm


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("/")

    if request.method == "POST":
        form = StudentSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("/")
    else:
        form = StudentSignUpForm()

    return render(request, "registration/signup.html", {"form": form})