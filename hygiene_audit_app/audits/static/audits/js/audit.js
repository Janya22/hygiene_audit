function getCookie(name) {
    let cookieValue = null;

    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');

        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();

            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }

    return cookieValue;
}

const csrftoken = getCookie('csrftoken');

function uploadPhoto(input, auditId, responseId) {

    const file = input.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("image", file);

    fetch(`/audit/${auditId}/response/${responseId}/upload-photo/`, {
        method: "POST",
        headers: {
            "X-CSRFToken": csrftoken
        },
        body: formData
    })
    .then(r => r.json())
    .then(data => {

        if (!data.success) {
            console.error("Upload failed");
            return;
        }

        const container = document.getElementById(`photos_${responseId}`);

        const wrapper = document.createElement("div");
        wrapper.className = "photo-wrapper";
        wrapper.id = `photo_${data.photo_id}`;

        wrapper.innerHTML = `
            <img src="${data.image_url}"
                 class="thumbnail"
                 onclick="openModal('${data.image_url}')">

            <button type="button"
                    class="delete-btn"
                    onclick="deletePhoto(${data.photo_id})">×</button>
        `;

        container.appendChild(wrapper);

        // IMPORTANT: reset file input so same image can be reselected
        input.value = "";
    });
}

function deletePhoto(photoId) {
    fetch(`/photo/${photoId}/delete/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': csrftoken
        }
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            const element = document.getElementById(`photo_${photoId}`);
            if (element) {
                element.remove();
            }
        }
    });
}

function openModal(url) {
    document.getElementById("modalImage").src = url;
    document.getElementById("imageModal").style.display = "flex";
}

function closeModal() {
    document.getElementById("imageModal").style.display = "none";
}

document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.photo-upload-input').forEach(input => {
        input.addEventListener('change', function () {
            uploadPhoto(this, this.dataset.auditId, this.dataset.responseId);
        });
    });

    document.addEventListener('click', function (event) {
        const target = event.target;

        if (target.matches('.delete-btn')) {
            const photoId = target.dataset.photoId;
            if (photoId) {
                deletePhoto(photoId);
            }
            return;
        }

        if (target.matches('.photo-thumb')) {
            openModal(target.src);
        }
    });
});
