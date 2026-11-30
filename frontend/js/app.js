
document.addEventListener("DOMContentLoaded", async function () {
    // ==========================================
    // AUTHENTICATION CHECK
    // ==========================================

    const accessToken = localStorage.getItem("access_token");

    if (!accessToken) {
        window.location.replace("login.html");
        return;
    }
        // Verify token with backend
    try {
        const authResponse = await fetch(
            "https://ai-resume-screening-gj82.onrender.com/api/auth/me",
            {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${accessToken}`
                }
            }
        );

        if (!authResponse.ok) {
            localStorage.removeItem("access_token");
            localStorage.removeItem("user");
            window.location.replace("login.html");
            return;
        }

        const currentUser = await authResponse.json();
        console.log("Authenticated user:", currentUser);
        // Display logged-in user's name
const loggedInUser = document.getElementById("loggedInUser");

if (loggedInUser) {
    loggedInUser.textContent = `Welcome, ${currentUser.full_name}`;
}

// Logout functionality
const logoutBtn = document.getElementById("logoutBtn");

if (logoutBtn) {
    logoutBtn.addEventListener("click", function () {
        localStorage.removeItem("access_token");
        localStorage.removeItem("user");

        window.location.replace("login.html");
    });
}

    } catch (error) {
        console.error("Authentication verification failed:", error);
        alert("Unable to verify your login. Please check your internet connection.");
        return;
    }

    // ==========================================
    // API CONFIGURATION
    // ==========================================

   const API_URL = "https://ai-resume-screening-gj82.onrender.com";

    // ==========================================
    // DASHBOARD ELEMENTS
    // ==========================================

    const resumeFiles = document.getElementById("resumeFiles");
    const dropZone = document.getElementById("dropZone");
    const uploadBtn = document.getElementById("uploadBtn");
    const uploadMessage = document.getElementById("uploadMessage");

    const selectedFilesSection =
        document.getElementById("selectedFilesSection");

    const selectedFilesList =
        document.getElementById("selectedFilesList");

    const selectedFileCount =
        document.getElementById("selectedFileCount");

    const clearFilesBtn =
        document.getElementById("clearFilesBtn");

    const totalResumes = document.getElementById("totalResumes");
    const shortlisted = document.getElementById("shortlisted");

    const candidateTable = document.getElementById("candidateTable");

    const jobTitle = document.getElementById("jobTitle");
    const jobDescription = document.getElementById("jobDescription");
    const analyzeBtn = document.getElementById("analyzeBtn");


    // ==========================================
    // CURRENT SCREENING SESSION
    // ==========================================

    let currentScreeningFileIds = [];
    let selectedFiles = [];

    // These counters belong only to this page session.
    // They reset automatically when the page is refreshed.
    let sessionShortlistedCount = 0;


    // ==========================================
    // SESSION DASHBOARD STATISTICS
    // ==========================================

    function updateSessionDashboardStats() {

        totalResumes.textContent = currentScreeningFileIds.length;
        shortlisted.textContent = sessionShortlistedCount;

    }


    // ==========================================
    // MESSAGE FUNCTION
    // ==========================================

    function showMessage(message, type = "info") {

        uploadMessage.textContent = message;
        uploadMessage.className = `upload-message mt-3 ${type}`;
        uploadMessage.hidden = false;

    }


    // ==========================================
    // FILE VALIDATION
    // ==========================================

    function validateFiles(files) {

        const allowedExtensions = [".pdf", ".docx"];

        return files.filter(file => {

            const extension = file.name
                .substring(file.name.lastIndexOf("."))
                .toLowerCase();

            return allowedExtensions.includes(extension);

        });

    }


    // ==========================================
    // ADD SELECTED FILES
    // ==========================================

    function addSelectedFiles(files) {

        const incomingFiles = Array.from(files);

        if (incomingFiles.length === 0) {
            return;
        }

        const validFiles = validateFiles(incomingFiles);
        const invalidCount = incomingFiles.length - validFiles.length;

        validFiles.forEach(file => {

            const alreadyExists = selectedFiles.some(existingFile =>
                existingFile.name === file.name &&
                existingFile.size === file.size &&
                existingFile.lastModified === file.lastModified
            );

            if (!alreadyExists) {
                selectedFiles.push(file);
            }

        });

        if (invalidCount > 0) {
            showMessage(
                `${invalidCount} unsupported file(s) were ignored. Only PDF and DOCX files are accepted.`,
                "error"
            );
        } else {
            uploadMessage.hidden = true;
        }

        updateSelectedFilesDisplay();

    }


    // ==========================================
    // DISPLAY SELECTED FILES
    // ==========================================

    function updateSelectedFilesDisplay() {

        selectedFilesList.innerHTML = "";

        selectedFileCount.textContent =
            `${selectedFiles.length} file(s)`;

        selectedFilesSection.hidden = selectedFiles.length === 0;

        uploadBtn.disabled =
            selectedFiles.length === 0 ||
            uploadBtn.dataset.uploading === "true";

        selectedFiles.forEach((file, index) => {

            const item = document.createElement("li");
            item.className = "selected-file-item";

            const fileInfo = document.createElement("div");
            fileInfo.className = "selected-file-info";

            const fileIcon = document.createElement("span");
            fileIcon.className = "file-type-icon";
            fileIcon.textContent =
                file.name.toLowerCase().endsWith(".pdf") ? "PDF" : "DOCX";

            const details = document.createElement("div");
            details.className = "file-details";

            const fileName = document.createElement("span");
            fileName.className = "file-name";
            fileName.textContent = file.name;

            const fileSize = document.createElement("span");
            fileSize.className = "file-size";
            fileSize.textContent = formatFileSize(file.size);

            details.appendChild(fileName);
            details.appendChild(fileSize);

            fileInfo.appendChild(fileIcon);
            fileInfo.appendChild(details);

            const removeButton = document.createElement("button");
            removeButton.type = "button";
            removeButton.className = "remove-file-btn";
            removeButton.textContent = "Remove";
            removeButton.disabled =
                uploadBtn.dataset.uploading === "true";

            removeButton.addEventListener("click", function () {

                selectedFiles.splice(index, 1);
                updateSelectedFilesDisplay();

            });

            item.appendChild(fileInfo);
            item.appendChild(removeButton);

            selectedFilesList.appendChild(item);

        });

    }


    // ==========================================
    // FORMAT FILE SIZE
    // ==========================================

    function formatFileSize(bytes) {

        if (bytes < 1024) {
            return bytes + " bytes";
        }

        if (bytes < 1024 * 1024) {
            return (bytes / 1024).toFixed(1) + " KB";
        }

        return (bytes / (1024 * 1024)).toFixed(2) + " MB";

    }


    // ==========================================
    // FILE INPUT EVENT
    // ==========================================

    resumeFiles.addEventListener("change", function () {

        addSelectedFiles(resumeFiles.files);

        // Clear the native input so the same file can be selected again.
        resumeFiles.value = "";

    });


    // ==========================================
    // DRAG AND DROP EVENTS
    // ==========================================

    ["dragenter", "dragover"].forEach(eventName => {

        dropZone.addEventListener(eventName, function (event) {

            event.preventDefault();
            event.stopPropagation();

            dropZone.classList.add("drag-active");

        });

    });


    ["dragleave", "drop"].forEach(eventName => {

        dropZone.addEventListener(eventName, function (event) {

            event.preventDefault();
            event.stopPropagation();

            dropZone.classList.remove("drag-active");

        });

    });


    dropZone.addEventListener("drop", function (event) {

        const files = event.dataTransfer.files;

        addSelectedFiles(files);

    });


    // ==========================================
    // CLEAR SELECTED FILES
    // ==========================================

    clearFilesBtn.addEventListener("click", function () {

        if (uploadBtn.dataset.uploading === "true") {
            return;
        }

        selectedFiles = [];

        updateSelectedFilesDisplay();

        showMessage("Selected files cleared.", "info");

    });


    // ==========================================
    // CANDIDATE RESULTS TABLE HEADER
    // ==========================================

    function createResultsTableHeader() {

        const table = candidateTable.closest("table");

        if (!table) {
            console.error("Candidate results table not found.");
            return;
        }

        let tableHead = table.querySelector("thead");

        if (!tableHead) {

            tableHead = document.createElement("thead");
            table.insertBefore(tableHead, table.firstChild);

        }

        tableHead.innerHTML = `
            <tr>
                <th>Rank</th>
                <th>Candidate Name</th>
                <th>Email</th>
                <th>Overall Match</th>
                <th>Skill Match (70%)</th>
                <th>Text Similarity (30%)</th>
                <th>Matched Skills</th>
                <th>Missing Skills</th>
            </tr>
        `;

    }


    // ==========================================
    // CREATE TABLE CELL
    // ==========================================

    function createCell(row, value, options = {}) {

        const cell = document.createElement("td");

        cell.textContent = value;

        if (options.bold) {
            cell.style.fontWeight = "bold";
        }

        if (options.color) {
            cell.style.color = options.color;
        }

        row.appendChild(cell);

    }


    // ==========================================
    // DISPLAY ANALYSIS RESULTS
    // ==========================================

    function displayAnalysisResults(results) {

        candidateTable.innerHTML = "";

        createResultsTableHeader();

        if (!results || results.length === 0) {

            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 8;
            cell.className = "text-center";
            cell.textContent = "No readable resumes found.";

            row.appendChild(cell);
            candidateTable.appendChild(row);

            return;
        }

        results.forEach((candidate, index) => {

            const row = document.createElement("tr");

            const overallScore =
                candidate.overall_match_percentage ?? 0;

            const skillScore =
                candidate.skill_match_percentage ?? 0;

            const textScore =
                candidate.text_similarity_percentage ?? 0;

            let scoreColor = "#c0392b";

            if (overallScore >= 70) {
                scoreColor = "#287a58";
            } else if (overallScore >= 40) {
                scoreColor = "#b7791f";
            }

            createCell(row, index + 1);

            createCell(
                row,
                candidate.candidate_name || "Not detected"
            );

            createCell(
                row,
                candidate.email || "Not detected"
            );

            createCell(
                row,
                overallScore + "%",
                {
                    bold: true,
                    color: scoreColor
                }
            );

            createCell(row, skillScore + "%");
            createCell(row, textScore + "%");

            createCell(
                row,
                (candidate.matched_skills || []).join(", ") || "None"
            );

            createCell(
                row,
                (candidate.missing_skills || []).join(", ") || "None"
            );

            candidateTable.appendChild(row);

        });

    }


    // ==========================================
    // UPLOAD RESUMES
    // ==========================================

    uploadBtn.addEventListener("click", async function (event) {

        event.preventDefault();

        if (selectedFiles.length === 0) {

            showMessage(
                "Please select at least one resume.",
                "error"
            );

            return;
        }

        const formData = new FormData();

        selectedFiles.forEach(file => {
            formData.append("files", file);
        });

        uploadBtn.dataset.uploading = "true";
        uploadBtn.disabled = true;
        uploadBtn.textContent = "Uploading...";

        updateSelectedFilesDisplay();

        showMessage(
            "Uploading your resumes. Please wait...",
            "info"
        );

        try {

            const response = await fetch(
                `${API_URL}/api/upload-resumes`,
                {
                    method: "POST",
                    headers: {
                        "Authorization": `Bearer ${localStorage.getItem("access_token")}`
                    },
                    body: formData
                }
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.detail || "Resume upload failed."
                );

            }

            const newFileIds = (data.files || [])
                .map(file => file.file_id)
                .filter(Boolean);

            if (newFileIds.length === 0) {
                throw new Error(
                    "The server did not return uploaded file IDs."
                );
            }

            currentScreeningFileIds.push(...newFileIds);

            // Update current-session resume count.
            // Historical database records are not included.
            sessionShortlistedCount = 0;
            updateSessionDashboardStats();

            candidateTable.innerHTML = "";

            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 8;
            cell.className = "text-center";

            cell.textContent =
                currentScreeningFileIds.length +
                " resume(s) ready for analysis.";

            row.appendChild(cell);
            candidateTable.appendChild(row);

            const uploadedCount = newFileIds.length;

            selectedFiles = [];
            updateSelectedFilesDisplay();

            showMessage(
                uploadedCount +
                " resume(s) uploaded successfully. " +
                currentScreeningFileIds.length +
                " resume(s) are ready for this screening session.",
                "success"
            );

        } catch (error) {

            showMessage(
                "Upload error: " + error.message,
                "error"
            );

            console.error("Upload error:", error);

        } finally {

            uploadBtn.dataset.uploading = "false";
            uploadBtn.textContent = "Upload Resumes";

            updateSelectedFilesDisplay();

        }

    });


    // ==========================================
    // ANALYZE RESUMES
    // ==========================================

    analyzeBtn.addEventListener("click", async function (event) {

        event.preventDefault();

        const title = jobTitle.value.trim();
        const description = jobDescription.value.trim();

        if (!title) {

            alert("Please enter a job title.");
            jobTitle.focus();

            return;
        }

        if (!description) {

            alert("Please enter a job description.");
            jobDescription.focus();

            return;
        }

        if (currentScreeningFileIds.length === 0) {

            alert("Please upload resumes before analyzing.");

            return;
        }

        analyzeBtn.disabled = true;
        analyzeBtn.textContent = "Analyzing...";

        try {

            const formData = new FormData();

            formData.append("job_title", title);
            formData.append("job_description", description);

            currentScreeningFileIds.forEach(fileId => {
                formData.append("file_ids", fileId);
            });

            const response = await fetch(
                `${API_URL}/api/analyze-resumes`,
                {
                    method: "POST",
                    headers: {
                        "Authorization": `Bearer ${localStorage.getItem("access_token")}`
                    },
                    body: formData
                }
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.detail || "Resume analysis failed."
                );

            }

            displayAnalysisResults(data.results);

            // Count shortlisted candidates from this session's results.
            sessionShortlistedCount = (data.results || []).filter(
                candidate =>
                    Number(candidate.overall_match_percentage ?? 0) >= 70
            ).length;

            updateSessionDashboardStats();

            alert(
                "Analysis completed for " +
                data.total_candidates +
                " candidate(s)."
            );

        } catch (error) {

            alert("Analysis error: " + error.message);

            console.error("Analysis error:", error);

        } finally {

            analyzeBtn.disabled = false;
            analyzeBtn.textContent = "Analyze Resumes";

        }

    });


    // ==========================================
    // BACKEND CONNECTION
    // ==========================================

    async function checkBackendConnection() {

        try {

            const response = await fetch(
                `${API_URL}/api/health`
            );

            if (!response.ok) {
                throw new Error("Backend connection failed.");
            }

            const data = await response.json();

            console.log("Backend connection:", data);

        } catch (error) {

            console.error(
                "Backend connection failed:",
                error
            );

        }

    }


    // ==========================================
    // INITIAL PAGE LOADING
    // ==========================================

    // Reset dashboard counters for every new page session.
    updateSessionDashboardStats();

    updateSelectedFilesDisplay();

    checkBackendConnection();

});
