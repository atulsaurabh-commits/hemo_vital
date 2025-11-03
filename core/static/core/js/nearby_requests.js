document.addEventListener("DOMContentLoaded", () => {
    const modal = document.getElementById("donorModal");
    const modalForm = document.getElementById("donorForm");
    const requestIdInput = document.getElementById("modal_request_id");
    const closeBtn = modal.querySelector(".close");

    // Open modal
    document.querySelectorAll(".respond-btn").forEach(btn => {
        btn.addEventListener("click", () => {
            requestIdInput.value = btn.dataset.requestId;
            modal.style.display = "block";
        });
    });

    // Close modal
    closeBtn.addEventListener("click", () => modal.style.display = "none");
    window.addEventListener("click", e => { if (e.target == modal) modal.style.display = "none"; });

    // Submit AJAX
    modalForm.addEventListener("submit", e => {
        e.preventDefault();
        const formData = new FormData(modalForm);

        fetch("{% url 'core:respond_to_request' %}", {
            method: "POST",
            headers: {'X-CSRFToken': formData.get('csrfmiddlewaretoken')},
            body: formData
        })
        .then(res => res.json())
        .then(data => {
            alert(data.message);
            if (data.status === "success") modal.style.display = "none";
        })
        .catch(err => alert("Something went wrong. Please try again."));
    });
});
