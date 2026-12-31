const uploads = document.querySelector('.upload_file');
const fileinput = document.querySelector(".upload_file input");
const title = document.querySelector('.upload_file h3');
uploads.addEventListener("dragover", function (event) {
    event.preventDefault();
    uploads.classList.add("dragging");
    title.textContent = "Drop your CSV file here";
})

uploads.addEventListener("dragleave", function (event) {
    if (!uploads.contains(event.relatedTarget)) {
        uploads.classList.remove("dragging");
        title.textContent = "Drag & drop your CSV file here";
    }
})
const eror = document.querySelector('.erors');
uploads.addEventListener("drop", function (event) {
    event.preventDefault();
    uploads.classList.remove("dragging");
    title.textContent = "Drag & drop your CSV file here";
    const file = event.dataTransfer.files;


    if (file.length !== 1) {
        eror.textContent = "Please select 1 file";
        return;
    }

    const files = file[0];

    if (!files.name.toLowerCase().endsWith(".csv")) {
        eror.textContent = "Please select CSV file";
        return;
    }


    if (files.size > 10 * 1024 * 1024) {
        eror.textContent = "Max file size is 10MB";
        return;
    }
    if (files.size === 0) {
        eror.textContent = "CSV file is empty";
        return;
    }

    eror.textContent = "";
    fileinput.files = file;
})


fileinput.addEventListener("change", function () {
    eror.textContent = "";
    const file = fileinput.files[0];

    if (!file) {
        return;
    }

    if (!file.name.toLowerCase().endsWith(".csv")) {
        eror.textContent = "Please select CSV file";
        fileinput.value = "";
        return;
    }

    if (file.size > 10 * 1024 * 1024) {
        eror.textContent = "Max file size is 10MB";
        fileinput.value = "";
        return;
    }

    if (file.size === 0) {
        eror.textContent = "CSV file is empty";
        fileinput.value = "";
        return;
    }

})


