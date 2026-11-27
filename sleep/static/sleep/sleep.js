// ==========================================
// SLEEPly LOGIN SYSTEM
// ==========================================

const loginForm = document.getElementById("loginForm");


// ==========================================
// LOGIN PAGE ELEMENTS
// ==========================================

if (loginForm) {

    const username =
        document.getElementById("username");

    const password =
        document.getElementById("password");

    const usernameError =
        document.getElementById("usernameError");

    const passwordError =
        document.getElementById("passwordError");

    const loginMessage =
        document.getElementById("loginMessage");

    const togglePassword =
        document.getElementById("togglePassword");

    const forgotPassword =
        document.getElementById("forgotPassword");


    // ==========================================
    // DEMO LOGIN CREDENTIALS
    // ==========================================

    const validUsername = "sleeply";

    const validPassword = "sleep123";


    // ==========================================
    // PASSWORD SHOW / HIDE
    // ==========================================

    togglePassword.addEventListener(
        "click",
        function() {

            if (password.type === "password") {

                password.type = "text";

                togglePassword.textContent =
                    "Hide";

            } else {

                password.type = "password";

                togglePassword.textContent =
                    "Show";
            }

        }
    );


    // ==========================================
    // LOGIN FORM
    // ==========================================

    loginForm.addEventListener(
        "submit",
        function(event) {

            event.preventDefault();


            // Clear previous errors

            usernameError.textContent = "";

            passwordError.textContent = "";

            loginMessage.textContent = "";

            loginMessage.className =
                "login-message";


            username.classList.remove(
                "login-input-error"
            );

            password.classList.remove(
                "login-input-error"
            );


            let valid = true;


            // ==================================
            // USERNAME VALIDATION
            // ==================================

            if (username.value.trim() === "") {

                usernameError.textContent =
                    "Please enter your username.";

                username.classList.add(
                    "login-input-error"
                );

                valid = false;
            }


            // ==================================
            // PASSWORD VALIDATION
            // ==================================

            if (password.value === "") {

                passwordError.textContent =
                    "Please enter your password.";

                password.classList.add(
                    "login-input-error"
                );

                valid = false;
            }


            // ==================================
            // CHECK CREDENTIALS
            // ==================================

            if (valid) {

                if (
                    username.value.trim() !== validUsername ||
                    password.value !== validPassword
                ) {

                    loginMessage.textContent =
                        "Incorrect username or password.";

                    loginMessage.classList.add(
                        "error"
                    );

                    username.classList.add(
                        "login-input-error"
                    );

                    password.classList.add(
                        "login-input-error"
                    );

                    valid = false;
                }

            }


            // ==================================
            // SUCCESSFUL LOGIN
            // ==================================

            if (valid) {

                loginMessage.textContent =
                    "Login successful! Opening your dashboard...";

                loginMessage.classList.add(
                    "success"
                );


                // Store login status

                localStorage.setItem(
                    "sleeplyLoggedIn",
                    "true"
                );


                localStorage.setItem(
                    "sleeplyUsername",
                    username.value.trim()
                );


                // Remember user

                const rememberMe =
                    document.getElementById(
                        "rememberMe"
                    );


                if (
                    rememberMe &&
                    rememberMe.checked
                ) {

                    localStorage.setItem(
                        "sleeplyRemember",
                        "true"
                    );

                }


                // Redirect to dashboard

                setTimeout(
                    function() {

                        window.location.href =
                            "/dashboard/";

                    },
                    800
                );

            }

        }
    );


    // ==========================================
    // FORGOT PASSWORD
    // ==========================================

    forgotPassword.addEventListener(
        "click",
        function(event) {

            event.preventDefault();

            alert(
                "Password reset will be available when Django authentication is connected."
            );

        }
    );

}



// ==========================================
// SLEEP ANALYSIS FORM VALIDATION
// ==========================================


const sleepForm = document.getElementById("sleepForm");


// ==========================================
// GET ELEMENTS
// ==========================================

const bedtime = document.getElementById("bedtime");
const wakeTime = document.getElementById("wakeTime");

const screenTime = document.getElementById("screenTime");
const stress = document.getElementById("stress");

const caffeine = document.getElementById("caffeine");
const exercise = document.getElementById("exercise");

const notes = document.getElementById("notes");

const characterCount =
    document.getElementById("characterCount");

const successMessage =
    document.getElementById("successMessage");


// ==========================================
// ERROR ELEMENTS
// ==========================================

const bedtimeError =
    document.getElementById("bedtimeError");

const wakeTimeError =
    document.getElementById("wakeTimeError");

const ratingError =
    document.getElementById("ratingError");

const screenTimeError =
    document.getElementById("screenTimeError");

const stressError =
    document.getElementById("stressError");

const caffeineError =
    document.getElementById("caffeineError");

const exerciseError =
    document.getElementById("exerciseError");

const notesError =
    document.getElementById("notesError");


// ==========================================
// CLEAR ALL ERRORS
// ==========================================

function clearErrors() {

    const errors = document.querySelectorAll(
        ".error-message"
    );

    errors.forEach(function(error) {
        error.textContent = "";
    });


    const inputs = document.querySelectorAll(
        "input, select, textarea"
    );

    inputs.forEach(function(input) {
        input.classList.remove("input-error");
        input.classList.remove("input-success");
    });
}


// ==========================================
// SHOW ERROR
// ==========================================

function showError(input, errorElement, message) {

    input.classList.add("input-error");

    errorElement.textContent = message;
}


// ==========================================
// SHOW SUCCESS
// ==========================================

function showSuccess(input) {

    input.classList.add("input-success");
}


// ==========================================
// VALIDATE TIME
// ==========================================

function validateTime() {

    let valid = true;


    // Check bedtime

    if (bedtime.value === "") {

        showError(
            bedtime,
            bedtimeError,
            "Please enter your bedtime."
        );

        valid = false;

    } else {

        showSuccess(bedtime);

    }


    // Check wake-up time

    if (wakeTime.value === "") {

        showError(
            wakeTime,
            wakeTimeError,
            "Please enter your wake-up time."
        );

        valid = false;

    } else {

        showSuccess(wakeTime);

    }


    // Compare times

    if (
        bedtime.value !== "" &&
        wakeTime.value !== "" &&
        bedtime.value === wakeTime.value
    ) {

        showError(
            wakeTime,
            wakeTimeError,
            "Bedtime and wake-up time cannot be the same."
        );

        valid = false;
    }


    return valid;
}


// ==========================================
// VALIDATE RATING
// ==========================================

function validateRating() {

    const selectedRating =
        document.querySelector(
            'input[name="rating"]:checked'
        );


    if (!selectedRating) {

        ratingError.textContent =
            "Please select a sleep quality rating.";

        return false;
    }


    return true;
}


// ==========================================
// VALIDATE SELECT
// ==========================================

function validateSelect(
    element,
    errorElement,
    message
) {

    if (element.value === "") {

        showError(
            element,
            errorElement,
            message
        );

        return false;
    }


    showSuccess(element);

    return true;
}


// ==========================================
// VALIDATE NOTES
// ==========================================

function validateNotes() {

    const text = notes.value.trim();


    // Notes are optional

    if (text.length > 300) {

        showError(
            notes,
            notesError,
            "Notes cannot exceed 300 characters."
        );

        return false;
    }


    if (text.length > 0) {

        showSuccess(notes);

    }


    return true;
}


// ==========================================
// FORM SUBMISSION
// ==========================================

sleepForm.addEventListener(
    "submit",
    function(event) {

        event.preventDefault();


        clearErrors();


        successMessage.style.display = "none";


        let isValid = true;


        // Validate time

        if (!validateTime()) {
            isValid = false;
        }


        // Validate rating

        if (!validateRating()) {
            isValid = false;
        }


        // Validate screen time

        if (
            !validateSelect(
                screenTime,
                screenTimeError,
                "Please select your screen time."
            )
        ) {

            isValid = false;

        }


        // Validate stress

        if (
            !validateSelect(
                stress,
                stressError,
                "Please select your stress level."
            )
        ) {

            isValid = false;

        }


        // Validate caffeine

        if (
            !validateSelect(
                caffeine,
                caffeineError,
                "Please select your caffeine intake."
            )
        ) {

            isValid = false;

        }


        // Validate exercise

        if (
            !validateSelect(
                exercise,
                exerciseError,
                "Please select your exercise duration."
            )
        ) {

            isValid = false;

        }


        // Validate notes

        if (!validateNotes()) {

            isValid = false;

        }


        // ==================================
        // FINAL RESULT
        // ==================================

        if (isValid) {

            successMessage.style.display = "block";


            // Scroll to success message

            successMessage.scrollIntoView({
                behavior: "smooth",
                block: "center"
            });


            console.log(
                "Sleep form submitted successfully."
            );


        } else {

            // Find first error

            const firstError =
                document.querySelector(
                    ".input-error"
                );


            if (firstError) {

                firstError.focus();

                firstError.scrollIntoView({
                    behavior: "smooth",
                    block: "center"
                });

            }

        }

    }
);


// ==========================================
// CHARACTER COUNTER
// ==========================================

notes.addEventListener(
    "input",
    function() {

        const length = notes.value.length;

        characterCount.textContent = length;


        if (length >= 280) {

            characterCount.style.color =
                "#ff6b6b";

        } else {

            characterCount.style.color =
                "#9999b5";

        }

    }
);


// ==========================================
// REAL-TIME VALIDATION
// ==========================================

bedtime.addEventListener(
    "change",
    function() {

        if (bedtime.value !== "") {

            bedtime.classList.remove(
                "input-error"
            );

            bedtime.classList.add(
                "input-success"
            );

            bedtimeError.textContent = "";

        }

    }
);


wakeTime.addEventListener(
    "change",
    function() {

        if (wakeTime.value !== "") {

            wakeTime.classList.remove(
                "input-error"
            );

            wakeTime.classList.add(
                "input-success"
            );

            wakeTimeError.textContent = "";

        }

    }
);


// ==========================================
// SELECT REAL-TIME VALIDATION
// ==========================================

const selectFields = [
    {
        element: screenTime,
        error: screenTimeError
    },

    {
        element: stress,
        error: stressError
    },

    {
        element: caffeine,
        error: caffeineError
    },

    {
        element: exercise,
        error: exerciseError
    }
];


selectFields.forEach(function(field) {

    field.element.addEventListener(
        "change",
        function() {

            if (field.element.value !== "") {

                field.element.classList.remove(
                    "input-error"
                );

                field.element.classList.add(
                    "input-success"
                );

                field.error.textContent = "";

            }

        }
    );

});

// ========================================
// PROFILE FORM VALIDATION
// ========================================

const profileForm =
    document.getElementById("profileForm");


if (profileForm) {

    const name =
        document.getElementById("name");

    const email =
        document.getElementById("email");

    const sleepGoal =
        document.getElementById("sleepGoal");

    const wakeTime =
        document.getElementById("wakeTime");


    const nameError =
        document.getElementById("nameError");

    const emailError =
        document.getElementById("emailError");

    const sleepGoalError =
        document.getElementById("sleepGoalError");

    const wakeTimeError =
        document.getElementById("wakeTimeError");


    const profileSuccess =
        document.getElementById("profileSuccess");


    profileForm.addEventListener(
        "submit",
        function(event) {

            event.preventDefault();


            // Clear errors

            nameError.textContent = "";
            emailError.textContent = "";
            sleepGoalError.textContent = "";
            wakeTimeError.textContent = "";

            name.classList.remove("input-error");
            email.classList.remove("input-error");
            sleepGoal.classList.remove("input-error");
            wakeTime.classList.remove("input-error");

            profileSuccess.style.display = "none";


            let valid = true;


            // ====================================
            // NAME
            // ====================================

            if (name.value.trim() === "") {

                nameError.textContent =
                    "Please enter your name.";

                name.classList.add("input-error");

                valid = false;

            }

            else if (name.value.trim().length < 2) {

                nameError.textContent =
                    "Name must contain at least 2 characters.";

                name.classList.add("input-error");

                valid = false;

            }

            else {

                name.classList.add("input-success");

            }


            // ====================================
            // EMAIL
            // ====================================

            const emailPattern =
                /^[^\s@]+@[^\s@]+\.[^\s@]+$/;


            if (email.value.trim() === "") {

                emailError.textContent =
                    "Please enter your email.";

                email.classList.add("input-error");

                valid = false;

            }

            else if (!emailPattern.test(email.value.trim())) {

                emailError.textContent =
                    "Please enter a valid email address.";

                email.classList.add("input-error");

                valid = false;

            }

            else {

                email.classList.add("input-success");

            }


            // ====================================
            // SLEEP GOAL
            // ====================================

            if (sleepGoal.value === "") {

                sleepGoalError.textContent =
                    "Please select your sleep goal.";

                sleepGoal.classList.add("input-error");

                valid = false;

            }

            else {

                sleepGoal.classList.add("input-success");

            }


            // ====================================
            // WAKE TIME
            // ====================================

            if (wakeTime.value === "") {

                wakeTimeError.textContent =
                    "Please select your usual wake time.";

                wakeTime.classList.add("input-error");

                valid = false;

            }

            else {

                wakeTime.classList.add("input-success");

            }


            // ====================================
            // SUCCESS
            // ====================================

            if (valid) {

                profileSuccess.style.display =
                    "block";

            }

        }
    );

}