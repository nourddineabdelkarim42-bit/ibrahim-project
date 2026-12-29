document.querySelectorAll(".toggle-password").forEach(function (button) {
    button.addEventListener("click", function () {
        var input = document.getElementById(button.dataset.target);
        if (!input) {
            return;
        }
        var showing = input.type === "password";
        input.type = showing ? "text" : "password";
        button.classList.toggle("is-visible", showing);
        button.setAttribute("aria-label", showing ? "Hide password" : "Show password");
    });
});
