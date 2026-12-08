document.addEventListener("DOMContentLoaded", async function () {

    // ==========================================
    // API CONFIGURATION
    // ==========================================

    const API_URL = "https://ai-resume-screening-gj82.onrender.com";

    const accessToken = localStorage.getItem("access_token");

    if (!accessToken) {
        window.location.replace("login.html");
        return;
    }

    let currentUser = null;
    let screeningSessionId = null;

    let selectedFiles = [];
    let currentScreeningFileIds = [];
    let sessionAnalysisResults = [];
    let sessionShortlistedCount = 0;


    // ==========================================
    // API HELPERS
    // ==========================================

    function getAuthHeaders() {
        return {
            Authorization: `Bearer ${localStorage.getItem("access_token")}`
        };
    }

    async function getResponseData(response) {
        const contentType = response.headers.get("content-type") || "";

        if (contentType.includes("application/json")) {
            return await response.json();
        }

        return {};
    }

    function getArray(data, possibleKeys = []) {
        if (Array.isArray(data)) {
            return data;
        }

        for (const key of possibleKeys) {
            if (Array.isArray(data?.[key])) {
                return data[key];
            }
        }

        return [];
    }

    function getValue(object, keys, fallback = "") {
        for (const key of keys) {
            if (object?.[key] !== undefined && object[key] !== null) {
                return object[key];
            }
        }

        return fallback;
    }

    

function formatDate(value) {
    if (!value) return "Not available";

    // Render timestamps without a timezone are treated as UTC.
    const normalizedValue =
        typeof value === "string" &&
        !/(Z|[+-]\d{2}:?\d{2})$/i.test(value)
            ? `${value}Z`
            : value;

    const date = new Date(normalizedValue);

    return Number.isNaN(date.getTime())
        ? "Not available"
        : date.toLocaleString("en-IN", {
            timeZone: "Asia/Kolkata",
            day: "2-digit",
            month: "2-digit",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit",
            hour12: true
        });
}



    function createCell(row, value, options = {}) {
        const cell = document.createElement("td");

        cell.textContent = value ?? "";

        if (options.bold) {
            cell.style.fontWeight = "bold";
        }

        if (options.color) {
            cell.style.color = options.color;
        }

        row.appendChild(cell);

        return cell;
    }

    function createButton(text, className, callback) {
        const button = document.createElement("button");

        button.type = "button";
        button.className = className;
        button.textContent = text;

        button.addEventListener("click", callback);

        return button;
    }

    function showTableMessage(table, columns, message, type = "") {
        if (!table) return;

        table.innerHTML = "";

        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = columns;
        cell.className = `text-center ${type}`;
        cell.textContent = message;

        row.appendChild(cell);
        table.appendChild(row);
    }


    // ==========================================
    // AUTHENTICATION
    // ==========================================

    try {
        const response = await fetch(`${API_URL}/api/auth/me`, {
            method: "GET",
            headers: getAuthHeaders()
        });

        if (!response.ok) {
            localStorage.removeItem("access_token");
            localStorage.removeItem("user");
            window.location.replace("login.html");
            return;
        }

        currentUser = await response.json();

        const loggedInUser = document.getElementById("loggedInUser");
        const sidebarUserName = document.getElementById("sidebarUserName");

        if (loggedInUser) {
            loggedInUser.textContent =
                `Welcome, ${currentUser.full_name || "User"}`;
        }

        if (sidebarUserName) {
            sidebarUserName.textContent =
                currentUser.full_name || "User";
        }

    } catch (error) {
        console.error("Authentication verification failed:", error);
        alert("Unable to verify your login. Please check your backend connection.");
        return;
    }

    const logoutBtn = document.getElementById("logoutBtn");

    if (logoutBtn) {
        logoutBtn.addEventListener("click", function () {
            localStorage.removeItem("access_token");
            localStorage.removeItem("user");
            window.location.replace("login.html");
        });
    }


    // ==========================================
    // SCREEN NAVIGATION
    // ==========================================

    
    const screenConfiguration = {
        dashboard: {
            id: "dashboardScreen",
            title: "Dashboard",
            description: "Welcome to your resume screening workspace"
        },
        resumes: {
            id: "resumesScreen",
            title: "Resumes",
            description: "View and manage uploaded resumes"
        },
        candidates: {
            id: "candidatesScreen",
            title: "Candidates",
            description: "Review candidates and their matching scores"
        },
        "analysis-history": {
            id: "analysisHistoryScreen",
            title: "Analysis History",
            description: "Review your previous screening sessions"
        },
        profile: {
            id: "profileScreen",
            title: "My Profile",
            description: "Manage your account information"
        },
        settings: {
            id: "settingsScreen",
            title: "Settings",
            description: "Manage your account security"
        }
    };

    const sidebarLinks = document.querySelectorAll("[data-screen]");
    const pageTitle = document.getElementById("pageTitle");
    const pageDescription = document.getElementById("pageDescription");

    function showScreen(screenName) {
        const configuration = screenConfiguration[screenName];

        if (!configuration) return;

        Object.values(screenConfiguration).forEach(screen => {
            const element = document.getElementById(screen.id);

            if (element) {
                element.hidden = true;
                element.classList.remove("active");
            }
        });

        const selectedScreen = document.getElementById(configuration.id);

        if (selectedScreen) {
            selectedScreen.hidden = false;
            selectedScreen.classList.add("active");
        }
    
        sidebarLinks.forEach(link => {
            link.classList.toggle(
                "active",
                link.dataset.screen === screenName
            );
        });
    

        if (pageTitle) {
            pageTitle.textContent = configuration.title;
        }

        if (pageDescription) {
            pageDescription.textContent = configuration.description;
        }
    

        if (screenName === "resumes") loadResumes();
        if (screenName === "candidates") loadCandidates();
        if (screenName === "analysis-history") loadAnalysisHistory();
        if (screenName === "profile") loadProfile();

        window.scrollTo({
            top: 0,
            behavior: "smooth"
        });
    }

    // Navigate when a sidebar link is clicked.
    sidebarLinks.forEach(link => {
        link.addEventListener("click", function (event) {
            event.preventDefault();

            const screenName = this.dataset.screen;

            if (window.location.hash !== `#${screenName}`) {
                window.location.hash = screenName;
            } else {
                showScreen(screenName);
            }
        });
    });


    // Support browser Back and Forward navigation.
    window.addEventListener("hashchange", function () {
        const screenName = window.location.hash.substring(1);
        showScreen(
            screenConfiguration[screenName] ? screenName : "dashboard"
        );
    });

    // Open the screen specified in the URL.
    const initialScreen = window.location.hash.substring(1);

    showScreen(
        screenConfiguration[initialScreen] ? initialScreen : "dashboard"
    );



    // ==========================================
    // CREATE SCREENING SESSION
    // ==========================================

    async function createScreeningSession() {
        const response = await fetch(
            `${API_URL}/api/screening-sessions`,
            {
                method: "POST",
                headers: getAuthHeaders()
            }
        );

        const data = await getResponseData(response);

        if (!response.ok || !data.session_id) {
            throw new Error(
                data.detail || "Could not create a screening session."
            );
        }

        screeningSessionId = data.session_id;

        console.log("New screening session:", screeningSessionId);
    }

    // A session is created only when the user starts an upload.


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
    // REQUIRED HTML ELEMENTS
    // ==========================================

    const requiredElements = {
        resumeFiles,
        dropZone,
        uploadBtn,
        uploadMessage,
        selectedFilesSection,
        selectedFilesList,
        selectedFileCount,
        clearFilesBtn,
        totalResumes,
        shortlisted,
        candidateTable,
        jobTitle,
        jobDescription,
        analyzeBtn
    };

    for (const [name, element] of Object.entries(requiredElements)) {
        if (!element) {
            console.error(`Required HTML element not found: ${name}`);

            alert(`Dashboard initialization failed. Missing element: ${name}`);
            return;
        }
    }


    // ==========================================
    // RESUME UPLOAD AND DASHBOARD STATISTICS
    // ==========================================

    function updateSessionDashboardStats() {
        totalResumes.textContent = currentScreeningFileIds.length;
        shortlisted.textContent = sessionShortlistedCount;
    }

    function showMessage(message, type = "info") {
        uploadMessage.textContent = message;
        uploadMessage.className = `upload-message mt-3 ${type}`;
        uploadMessage.hidden = false;
    }

    function clearMessage() {
        uploadMessage.textContent = "";
        uploadMessage.hidden = true;
    }

    function updateSelectedFilesDisplay() {
        selectedFilesList.innerHTML = "";

        selectedFiles.forEach((file, index) => {
            const listItem = document.createElement("li");
            listItem.className = "selected-file-item";

            const fileName = document.createElement("span");
            fileName.textContent = file.name;

            const removeButton = createButton(
                "Remove",
                "btn btn-sm btn-outline-danger",
                function () {
                    selectedFiles.splice(index, 1);
                    updateSelectedFilesDisplay();
                }
            );

            listItem.append(fileName, removeButton);
            selectedFilesList.appendChild(listItem);
        });

        selectedFileCount.textContent =
            `${selectedFiles.length} file${selectedFiles.length === 1 ? "" : "s"}`;

        selectedFilesSection.hidden = selectedFiles.length === 0;

        uploadBtn.disabled = selectedFiles.length === 0;
    }

    function addSelectedFiles(files) {
        const incomingFiles = Array.from(files || []);

        const validFiles = incomingFiles.filter(file => {
            const extension = file.name.split(".").pop().toLowerCase();

            return extension === "pdf" || extension === "docx";
        });

        const invalidCount = incomingFiles.length - validFiles.length;

        validFiles.forEach(file => {
            const alreadySelected = selectedFiles.some(
                existingFile =>
                    existingFile.name === file.name &&
                    existingFile.size === file.size
            );

            if (!alreadySelected) {
                selectedFiles.push(file);
            }
        });

        updateSelectedFilesDisplay();

        if (invalidCount > 0) {
            showMessage(
                "Only PDF and DOCX files are supported. Unsupported files were ignored.",
                "error"
            );
        } else {
            clearMessage();
        }
    }

    resumeFiles.addEventListener("change", function () {
        addSelectedFiles(this.files);
        this.value = "";
    });

    if (dropZone) {
        dropZone.addEventListener("dragover", function (event) {
            event.preventDefault();
            dropZone.classList.add("drag-over");
        });

        dropZone.addEventListener("dragleave", function () {
            dropZone.classList.remove("drag-over");
        });

        dropZone.addEventListener("drop", function (event) {
            event.preventDefault();
            dropZone.classList.remove("drag-over");

            addSelectedFiles(event.dataTransfer.files);
        });
    }

    clearFilesBtn.addEventListener("click", function () {
        selectedFiles = [];
        updateSelectedFilesDisplay();
        clearMessage();
    });

    uploadBtn.addEventListener("click", async function () {
        if (selectedFiles.length === 0) {
            showMessage("Please select at least one resume.", "error");
            return;
        }

        uploadBtn.disabled = true;
        uploadBtn.textContent = "Uploading...";

        try {
            if (!screeningSessionId) {
                await createScreeningSession();
            }

            const formData = new FormData();
            formData.append("session_id", screeningSessionId);

            selectedFiles.forEach(file => {
                formData.append("files", file);
            });

            const response = await fetch(
                `${API_URL}/api/upload-resumes`,
                {
                    method: "POST",
                    headers: getAuthHeaders(),
                    body: formData
                }
            );

            const data = await getResponseData(response);

            if (!response.ok) {
                throw new Error(data.detail || "Resume upload failed.");
            }

            const uploadedFiles = getArray(data, [
                "uploaded_files",
                "resumes",
                "files"
            ]);

            // The analysis endpoint expects the stored filename (file_id),
            // not the database resume_id.
            const uploadedIds = uploadedFiles
                .map(file => getValue(file, [
                    "file_id",
                    "stored_filename"
                ], null))
                .filter(id => id !== null);

            currentScreeningFileIds = [
                ...new Set([
                    ...currentScreeningFileIds,
                    ...uploadedIds
                ])
            ];

            showMessage(
                data.message || "Resumes uploaded successfully.",
                "success"
            );

            selectedFiles = [];
            updateSelectedFilesDisplay();
            updateSessionDashboardStats();

            await loadResumes();

        } catch (error) {
            console.error("Resume upload error:", error);
            showMessage(error.message, "error");

        } finally {
            uploadBtn.disabled = selectedFiles.length === 0;
            uploadBtn.textContent = "Upload Resumes";
        }
    });


    // ==========================================
    // RESUME ANALYSIS
    // ==========================================

    function displayCandidateResults(results) {
        candidateTable.innerHTML = "";

        if (!Array.isArray(results) || results.length === 0) {
            showTableMessage(
                candidateTable,
                8,
                "No candidate results available."
            );
            return;
        }

        results.forEach((candidate, index) => {
            const row = document.createElement("tr");

            createCell(row, index + 1);
            createCell(row, getValue(candidate, [
                "candidate_name",
                "full_name",
                "name"
            ], "Not available"));

            createCell(row, getValue(candidate, [
                "email",
                "candidate_email"
            ], "Not available"));

            const overallMatch = getValue(candidate, [
                "overall_match_percentage",
                "overall_match",
                "overall_score"
            ], 0);

            createCell(row, `${Number(overallMatch).toFixed(2)}%`, {
                bold: true
            });

            const skillMatch = getValue(candidate, [
                "skill_match_percentage",
                "skill_match",
                "skill_score"
            ], 0);

            createCell(row, `${Number(skillMatch).toFixed(2)}%`);

            const textSimilarity = getValue(candidate, [
                "text_similarity_percentage",
                "text_similarity",
                "similarity_score"
            ], 0);

            createCell(row, `${Number(textSimilarity).toFixed(2)}%`);

            const matchedSkills = getValue(candidate, [
                "matched_skills"
            ], []);

            createCell(
                row,
                Array.isArray(matchedSkills)
                    ? matchedSkills.join(", ")
                    : matchedSkills
            );

            const missingSkills = getValue(candidate, [
                "missing_skills"
            ], []);

            createCell(
                row,
                Array.isArray(missingSkills)
                    ? missingSkills.join(", ")
                    : missingSkills
            );

            candidateTable.appendChild(row);
        });
    }

    // ==========================================
    // DASHBOARD ELEMENTS
    // ==========================================


    // ==========================================
    // REQUIRED HTML ELEMENTS
    // ==========================================



    // ==========================================
    // RESUME UPLOAD AND DASHBOARD STATISTICS
    // ==========================================

    function updateSessionDashboardStats() {
        totalResumes.textContent = currentScreeningFileIds.length;
        shortlisted.textContent = sessionShortlistedCount;
    }

    function showMessage(message, type = "info") {
        uploadMessage.textContent = message;
        uploadMessage.className = `upload-message mt-3 ${type}`;
        uploadMessage.hidden = false;
    }

    function clearMessage() {
        uploadMessage.textContent = "";
        uploadMessage.hidden = true;
    }

    function updateSelectedFilesDisplay() {
        selectedFilesList.innerHTML = "";

        selectedFiles.forEach((file, index) => {
            const listItem = document.createElement("li");
            listItem.className = "selected-file-item";

            const fileName = document.createElement("span");
            fileName.textContent = file.name;

            const removeButton = createButton(
                "Remove",
                "btn btn-sm btn-outline-danger",
                function () {
                    selectedFiles.splice(index, 1);
                    updateSelectedFilesDisplay();
                }
            );

            listItem.append(fileName, removeButton);
            selectedFilesList.appendChild(listItem);
        });

        selectedFileCount.textContent =
            `${selectedFiles.length} file${selectedFiles.length === 1 ? "" : "s"}`;

        selectedFilesSection.hidden = selectedFiles.length === 0;

        uploadBtn.disabled = selectedFiles.length === 0;
    }

    function addSelectedFiles(files) {
        const incomingFiles = Array.from(files || []);

        const validFiles = incomingFiles.filter(file => {
            const extension = file.name.split(".").pop().toLowerCase();

            return extension === "pdf" || extension === "docx";
        });

        const invalidCount = incomingFiles.length - validFiles.length;

        validFiles.forEach(file => {
            const alreadySelected = selectedFiles.some(
                existingFile =>
                    existingFile.name === file.name &&
                    existingFile.size === file.size
            );

            if (!alreadySelected) {
                selectedFiles.push(file);
            }
        });

        updateSelectedFilesDisplay();

        if (invalidCount > 0) {
            showMessage(
                "Only PDF and DOCX files are supported. Unsupported files were ignored.",
                "error"
            );
        } else {
            clearMessage();
        }
    }

    resumeFiles.addEventListener("change", function () {
        addSelectedFiles(this.files);
        this.value = "";
    });

    if (dropZone) {
        dropZone.addEventListener("dragover", function (event) {
            event.preventDefault();
            dropZone.classList.add("drag-over");
        });

        dropZone.addEventListener("dragleave", function () {
            dropZone.classList.remove("drag-over");
        });

        dropZone.addEventListener("drop", function (event) {
            event.preventDefault();
            dropZone.classList.remove("drag-over");

            addSelectedFiles(event.dataTransfer.files);
        });
    }

    clearFilesBtn.addEventListener("click", function () {
        selectedFiles = [];
        updateSelectedFilesDisplay();
        clearMessage();
    });

    uploadBtn.addEventListener("click", async function () {
        if (selectedFiles.length === 0) {
            showMessage("Please select at least one resume.", "error");
            return;
        }

        uploadBtn.disabled = true;
        uploadBtn.textContent = "Uploading...";

        try {
            if (!screeningSessionId) {
                await createScreeningSession();
            }

            const formData = new FormData();
            formData.append("session_id", screeningSessionId);

            selectedFiles.forEach(file => {
                formData.append("files", file);
            });

            const response = await fetch(
                `${API_URL}/api/upload-resumes`,
                {
                    method: "POST",
                    headers: getAuthHeaders(),
                    body: formData
                }
            );

            const data = await getResponseData(response);

            if (!response.ok) {
                throw new Error(data.detail || "Resume upload failed.");
            }

            const uploadedFiles = getArray(data, [
                "uploaded_files",
                "resumes",
                "files"
            ]);

            // The analysis endpoint expects the stored filename (file_id),
            // not the database resume_id.
            const uploadedIds = uploadedFiles
                .map(file => getValue(file, [
                    "file_id",
                    "stored_filename"
                ], null))
                .filter(id => id !== null);

            currentScreeningFileIds = [
                ...new Set([
                    ...currentScreeningFileIds,
                    ...uploadedIds
                ])
            ];

            showMessage(
                data.message || "Resumes uploaded successfully.",
                "success"
            );

            selectedFiles = [];
            updateSelectedFilesDisplay();
            updateSessionDashboardStats();

            await loadResumes();

        } catch (error) {
            console.error("Resume upload error:", error);
            showMessage(error.message, "error");

        } finally {
            uploadBtn.disabled = selectedFiles.length === 0;
            uploadBtn.textContent = "Upload Resumes";
        }
    });

    // ==========================================
    // RESUME ANALYSIS
    // ==========================================

    function displayCandidateResults(results) {
        candidateTable.innerHTML = "";

        if (!Array.isArray(results) || results.length === 0) {
            showTableMessage(
                candidateTable,
                8,
                "No candidate results available."
            );
            return;
        }

        results.forEach((candidate, index) => {
            const row = document.createElement("tr");

            createCell(row, index + 1);
            createCell(row, getValue(candidate, [
                "candidate_name",
                "full_name",
                "name"
            ], "Not available"));

            createCell(row, getValue(candidate, [
                "email",
                "candidate_email"
            ], "Not available"));

            const overallMatch = getValue(candidate, [
                "overall_match_percentage",
                "overall_match",
                "overall_score"
            ], 0);

            createCell(row, `${Number(overallMatch).toFixed(2)}%`, {
                bold: true
            });

            const skillMatch = getValue(candidate, [
                "skill_match_percentage",
                "skill_match",
                "skill_score"
            ], 0);

            createCell(row, `${Number(skillMatch).toFixed(2)}%`);

            const textSimilarity = getValue(candidate, [
                "text_similarity_percentage",
                "text_similarity",
                "similarity_score"
            ], 0);

            createCell(row, `${Number(textSimilarity).toFixed(2)}%`);

            const matchedSkills = getValue(candidate, [
                "matched_skills"
            ], []);

            createCell(
                row,
                Array.isArray(matchedSkills)
                    ? matchedSkills.join(", ")
                    : matchedSkills
            );

            const missingSkills = getValue(candidate, [
                "missing_skills"
            ], []);

            createCell(
                row,
                Array.isArray(missingSkills)
                    ? missingSkills.join(", ")
                    : missingSkills
            );

            candidateTable.appendChild(row);
        });
    }

    analyzeBtn.addEventListener("click", async function () {
        const title = jobTitle.value.trim();
        const description = jobDescription.value.trim();

        if (!title || !description) {
            alert("Please enter both Job Title and Job Description.");
            return;
        }

        if (currentScreeningFileIds.length === 0) {
            alert("Please upload resumes before starting the analysis.");
            return;
        }

        analyzeBtn.disabled = true;
        analyzeBtn.textContent = "Analyzing...";

        try {
            const formData = new FormData();
            formData.append("session_id", screeningSessionId);
            formData.append("job_title", title);
            formData.append("job_description", description);

            currentScreeningFileIds.forEach(fileId => {
                formData.append("file_ids", fileId);
            });

            const response = await fetch(
                `${API_URL}/api/analyze-resumes`,
                {
                    method: "POST",
                    headers: getAuthHeaders(),
                    body: formData
                }
            );

            const data = await getResponseData(response);

            if (!response.ok) {
                throw new Error(data.detail || "Resume analysis failed.");
            }

            const results = getArray(data, [
                "results",
                "candidates",
                "analysis_results"
            ]);

            sessionAnalysisResults = results;

            sessionShortlistedCount = results.filter(candidate => {
                const score = Number(getValue(candidate, [
                    "overall_match_percentage",
                    "overall_match",
                    "overall_score"
                ], 0));

                return score >= 70;
            }).length;

            displayCandidateResults(results);
            updateSessionDashboardStats();

            alert(data.message || "Resume analysis completed successfully.");

            await loadAnalysisHistory();
            await loadCandidates();

        } catch (error) {
            console.error("Resume analysis error:", error);
            alert(error.message);

        } finally {
            analyzeBtn.disabled = false;
            analyzeBtn.textContent = "Analyze Resumes";
        }
    });


    // ==========================================
    // RESUMES SCREEN
    // ==========================================

    async function loadResumes() {
        const resumeTable = document.getElementById("resumeTable");

        if (!resumeTable) return;

        showTableMessage(resumeTable, 5, "Loading resumes...");

        try {
            const response = await fetch(
                `${API_URL}/api/resumes`,
                {
                    method: "GET",
                    headers: getAuthHeaders()
                }
            );

            const data = await getResponseData(response);

            if (!response.ok) {
                throw new Error(data.detail || "Unable to load resumes.");
            }

            const resumes = getArray(data, [
                "resumes",
                "data"
            ]);

            resumeTable.innerHTML = "";

            // Create or reuse the Delete All button container.
            let deleteAllContainer = document.getElementById("deleteAllResumesContainer");

            if (!deleteAllContainer) {
                deleteAllContainer = document.createElement("div");
                deleteAllContainer.id = "deleteAllResumesContainer";
                deleteAllContainer.className = "d-flex justify-content-end mb-3";
            }

            const tableElement = resumeTable.closest("table");

            if (tableElement && tableElement.parentElement) {
                tableElement.parentElement.insertBefore(
                    deleteAllContainer,
                    tableElement
                );
            }

            let deleteAllButton = document.getElementById("deleteAllResumesBtn");

            if (!deleteAllButton) {
                deleteAllButton = createButton(
                    "Delete All",
                    "btn btn-danger btn-sm",
                    deleteAllResumes
                );

                deleteAllButton.id = "deleteAllResumesBtn";
                deleteAllContainer.appendChild(deleteAllButton);
            }

            deleteAllButton.hidden = resumes.length === 0;
            deleteAllContainer.hidden = resumes.length === 0;

            if (resumes.length === 0) {
                showTableMessage(
                    resumeTable,
                    5,
                    "No resumes uploaded yet."
                );
                return;
            }

            resumes.forEach(resume => {
                const row = document.createElement("tr");

                createCell(row, getValue(resume, [
                    "file_name",
                    "filename",
                    "original_filename"
                ], "Not available"));

                createCell(row, getValue(resume, [
                    "candidate_name",
                    "full_name"
                ], "Not available"));

                createCell(row, getValue(resume, [
                    "file_format",
                    "file_type"
                ],"Not available"));

                createCell(row, formatDate(getValue(resume, [
                    "uploaded_at",
                    "created_at"
                ], null)));

                const actionCell = document.createElement("td");

                const viewButton = createButton(
                    "View",
                    "btn btn-sm btn-outline-success me-2",
                    () => viewResume(resume)
                );

                const downloadButton = createButton(
                    "Download",
                    "btn btn-sm btn-outline-primary me-2",
                    () => downloadResume(resume)
                );

                const deleteButton = createButton(
                    "Delete",
                    "btn btn-sm btn-outline-danger",
                    () => deleteResume(resume)
                );

                actionCell.appendChild(viewButton);
                actionCell.appendChild(downloadButton);
                actionCell.appendChild(deleteButton);

                row.appendChild(actionCell);
                 resumeTable.appendChild(row);
            });
        } catch (error) {
            console.error("Load resumes error:", error);

            showTableMessage(
                resumeTable,
                5,
                "Unable to load resumes. Please try again.",
                "text-danger"
            );
        }
    }


    // ==========================================
    // DELETE INDIVIDUAL RESUME
    // ==========================================

    async function deleteResume(resume) {
        const resumeId = getValue(resume, [
            "resume_id",
            "id"
        ], null);

        if (!resumeId) {
            alert("Resume ID is not available. Cannot delete this resume.");
            return;
        }

        const fileName = getValue(resume, [
            "file_name",
            "filename",
            "original_filename"
        ], "this resume");

        const confirmed = confirm(
            `Are you sure you want to delete "${fileName}"? This action cannot be undone.`
        );

        if (!confirmed) return;

        try {
            const response = await fetch(
                `${API_URL}/api/resumes/${resumeId}`,
                {
                    method: "DELETE",
                    headers: getAuthHeaders()
                }
            );

            const data = await getResponseData(response);

            if (!response.ok) {
                throw new Error(data.detail || "Unable to delete resume.");
            }

            alert(data.message || "Resume deleted successfully.");

            await loadResumes();

        } catch (error) {
            console.error("Delete resume error:", error);
            alert(error.message);
        }
    }


    // ==========================================
    // DELETE ALL RESUMES
    // ==========================================

    async function deleteAllResumes() {
        const confirmed = confirm(
            "WARNING: Are you sure you want to delete ALL uploaded resumes? This action cannot be undone."
        );

        if (!confirmed) return;

        const secondConfirmation = confirm(
            "Please confirm once more. All uploaded resumes will be permanently deleted."
        );

        if (!secondConfirmation) return;

        const deleteAllButton = document.getElementById("deleteAllResumesBtn");

        if (deleteAllButton) {
            deleteAllButton.disabled = true;
            deleteAllButton.textContent = "Deleting...";
        }

        try {
            const response = await fetch(
                `${API_URL}/api/resumes/all`,
                {
                    method: "DELETE",
                    headers: getAuthHeaders()
                }
            );

            const data = await getResponseData(response);

            if (!response.ok) {
                throw new Error(data.detail || "Unable to delete resumes.");
            }

            alert(data.message || "All resumes deleted successfully.");

            currentScreeningFileIds = [];
            sessionAnalysisResults = [];
            sessionShortlistedCount = 0;

            updateSessionDashboardStats();

            await loadResumes();
            await loadCandidates();
            await loadAnalysisHistory();

        } catch (error) {
            console.error("Delete all resumes error:", error);
            alert(error.message);

        } finally {
            if (deleteAllButton) {
                deleteAllButton.disabled = false;
                deleteAllButton.textContent = "Delete All";
            }
        }
    }


    // ==========================================
    // DOWNLOAD RESUME
    // ==========================================

    async function downloadResume(resume) {
        const resumeId = getValue(resume, [
            "resume_id",
            "file_id",
            "id"
        ], null);

        if (!resumeId) {
            alert("Resume ID is not available.");
            return;
        }

        try {
            const response = await fetch(
                `${API_URL}/api/download-resume/${resumeId}`,
                {
                    method: "GET",
                    headers: getAuthHeaders()
                }
            );

            if (!response.ok) {
                const data = await getResponseData(response);
                throw new Error(data.detail || "Unable to download resume.");
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);

            const link = document.createElement("a");
            link.href = url;
            link.download = getValue(resume, [
                "file_name",
                "filename",
                "original_filename"
            ], "resume");

            document.body.appendChild(link);
            link.click();
            link.remove();

            window.URL.revokeObjectURL(url);

        } catch (error) {
            console.error("Download resume error:", error);
            alert(error.message);
        }
    }

    async function viewResume(resume) {
    const fileName = getValue(resume, [
        "file_name",
        "filename",
        "original_filename"
    ], "");

    const extension = fileName.split(".").pop().toLowerCase();

    // Word documents are downloaded instead of opened in the browser.
    if (extension !== "pdf") {
        await downloadResume(resume);
        return;
    }

    // Open a new tab immediately to avoid popup blocking.
    const newTab = window.open("", "_blank");

    if (!newTab) {
        alert("Please allow pop-ups to view the resume.");
        return;
    }

    try {
        const resumeId = getValue(resume, [
            "resume_id",
            "file_id",
            "id"
        ], null);

        if (!resumeId) {
            throw new Error("Resume ID is not available.");
        }

        const response = await fetch(
            `${API_URL}/api/download-resume/${resumeId}`,
            {
                method: "GET",
                headers: getAuthHeaders()
            }
        );

        if (!response.ok) {
            const data = await getResponseData(response);
            throw new Error(data.detail || "Unable to view resume.");
        }

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);

        newTab.location.href = url;

        setTimeout(() => {
            window.URL.revokeObjectURL(url);
        }, 60000);

    } catch (error) {
        newTab.close();
        console.error("View resume error:", error);
        alert(error.message);
    }
}
    // ==========================================
    // CANDIDATES SCREEN
    // ==========================================

    async function loadCandidates() {
        const candidateScreenTable =
            document.getElementById("candidateScreenTable");

        if (!candidateScreenTable) return;

        showTableMessage(
            candidateScreenTable,
            6,
            "Loading candidates..."
        );

        try {
            const response = await fetch(
                `${API_URL}/api/candidates`,
                {
                    method: "GET",
                    headers: getAuthHeaders()
                }
            );

            const data = await getResponseData(response);

            if (!response.ok) {
                throw new Error(data.detail || "Unable to load candidates.");
            }

            const candidates = getArray(data, [
                "candidates",
                "data"
            ]);

            candidateScreenTable.innerHTML = "";

            if (candidates.length === 0) {
                showTableMessage(
                    candidateScreenTable,
                    6,
                    "No candidates found."
                );
                return;
            }

            candidates.forEach(candidate => {
                const row = document.createElement("tr");

                createCell(row, getValue(candidate, [
                    "full_name",
                    "candidate_name",
                    "name"
                ], "Not available"));

                createCell(row, getValue(candidate, [
                    "email",
                    "candidate_email"
                ], "Not available"));

                createCell(row, getValue(candidate, [
                    "phone",
                    "phone_number"
                ], "Not available"));

                const overallMatch = getValue(candidate, [
                    "overall_match_percentage",
                    "overall_match",
                    "overall_score"
                ], null);

                createCell(
                    row,
                    overallMatch === null
                        ? "Not available"
                        : `${Number(overallMatch).toFixed(2)}%`
                );

                createCell(row, getValue(candidate, [
                    "status"
                ], "Not available"));

                const actionCell = document.createElement("td");

                const viewButton = createButton(
                    "View",
                    "btn btn-sm btn-outline-primary",
                    () => viewCandidateDetails(candidate)
                );

                actionCell.appendChild(viewButton);
                row.appendChild(actionCell);

                candidateScreenTable.appendChild(row);
            });

        } catch (error) {
            console.error("Load candidates error:", error);

            showTableMessage(
                candidateScreenTable,
                6,
                "Unable to load candidates. Please try again.",
                "text-danger"
            );
        }
    }

        async function viewCandidateDetails(candidate) {
        const modalElement = document.getElementById("candidateDetailsModal");

        if (!modalElement) {
            alert("Candidate details view is not available.");
            return;
        }

        const setText = (id, value, fallback = "Not available") => {
            const element = document.getElementById(id);

            if (element) {
                element.textContent =
                    value === undefined || value === null || value === ""
                        ? fallback
                        : value;
            }
        };

        function renderSkills(elementId, skills) {
            const container = document.getElementById(elementId);

            if (!container) return;

            container.innerHTML = "";

            if (typeof skills === "string") {
                try {
                    skills = JSON.parse(skills);
                } catch {
                    skills = skills
                        .split(",")
                        .map(skill => skill.trim())
                        .filter(Boolean);
                }
            }

            if (!Array.isArray(skills) || skills.length === 0) {
                const emptyText = document.createElement("span");
                emptyText.className = "text-muted";
                emptyText.textContent = "Not available";
                container.appendChild(emptyText);
                return;
            }

            skills.forEach(skill => {
                const badge = document.createElement("span");
                badge.className = "badge text-bg-primary me-1 mb-1";
                badge.textContent = skill;
                container.appendChild(badge);
            });
        }

        // Display candidate information immediately.
        setText("candidateModalName", getValue(candidate, [
            "full_name",
            "candidate_name",
            "name"
        ]));

        setText("candidateModalEmail", getValue(candidate, [
            "email",
            "candidate_email"
        ]));

        setText("candidateModalPhone", getValue(candidate, [
            "phone",
            "phone_number"
        ]));

        const overallMatch = getValue(candidate, [
            "overall_match_percentage",
            "overall_match",
            "overall_score"
        ], null);

        setText(
            "candidateModalOverallMatch",
            overallMatch === null
                ? null
                : `${Number(overallMatch).toFixed(2)}%`
        );

        const skillMatch = getValue(candidate, [
            "skill_match_percentage",
            "skill_match",
            "skill_score"
        ], null);

        setText(
            "candidateModalSkillMatch",
            skillMatch === null
                ? null
                : `${Number(skillMatch).toFixed(2)}%`
        );

        const textSimilarity = getValue(candidate, [
            "text_similarity_percentage",
            "text_similarity",
            "similarity_score"
        ], null);

        setText(
            "candidateModalTextSimilarity",
            textSimilarity === null
                ? null
                : `${Number(textSimilarity).toFixed(2)}%`
        );

        setText(
            "candidateModalStatus",
            getValue(candidate, ["status"], "Status unavailable")
        );

        // Show loading messages while fetching detailed skills.
        renderSkills("candidateModalMatchedSkills", []);
        renderSkills("candidateModalMissingSkills", []);

        const modal = bootstrap.Modal.getOrCreateInstance(modalElement);
        modal.show();

        try {
            const candidateId = getValue(candidate, [
                "candidate_id",
                "id"
            ], null);

            if (!candidateId) {
                throw new Error("Candidate ID is missing.");
            }

            // Fetch detailed candidate information.
            const response = await fetch(
                `${API_URL}/api/candidates/${candidateId}`,
                {
                    method: "GET",
                    headers: getAuthHeaders()
                }
            );

            const details = await getResponseData(response);

            if (!response.ok) {
                throw new Error(
                    details.detail || "Unable to load candidate details."
                );
            }

            // Collect analyses from all resumes.
            const resumes = getArray(details, ["resumes"]);
            const allAnalyses = [];

            resumes.forEach(resume => {
                const analyses = getArray(resume, ["analyses"]);

                analyses.forEach(analysis => {
                    allAnalyses.push(analysis);
                });
            });

            // Find the latest analysis.
            allAnalyses.sort((a, b) => {
                const dateA = new Date(a.analyzed_at || 0).getTime();
                const dateB = new Date(b.analyzed_at || 0).getTime();

                if (dateB !== dateA) {
                    return dateB - dateA;
                }

                return Number(b.analysis_id || 0) -
                    Number(a.analysis_id || 0);
            });

            const latestAnalysis = allAnalyses[0];

            if (!latestAnalysis) {
                renderSkills("candidateModalMatchedSkills", []);
                renderSkills("candidateModalMissingSkills", []);
                return;
            }

            // Display skills from the latest analysis.
            renderSkills(
                "candidateModalMatchedSkills",
                getValue(latestAnalysis, ["matched_skills"], [])
            );

            renderSkills(
                "candidateModalMissingSkills",
                getValue(latestAnalysis, ["missing_skills"], [])
            );

            // Update scores using the detailed analysis.
            const latestOverall = getValue(
                latestAnalysis,
                ["overall_match_percentage"],
                null
            );

            const latestSkill = getValue(
                latestAnalysis,
                ["skill_match_percentage"],
                null
            );

            const latestSimilarity = getValue(
                latestAnalysis,
                ["text_similarity_percentage"],
                null
            );

            if (latestOverall !== null) {
                setText(
                    "candidateModalOverallMatch",
                    `${Number(latestOverall).toFixed(2)}%`
                );
            }

            if (latestSkill !== null) {
                setText(
                    "candidateModalSkillMatch",
                    `${Number(latestSkill).toFixed(2)}%`
                );
            }

            if (latestSimilarity !== null) {
                setText(
                    "candidateModalTextSimilarity",
                    `${Number(latestSimilarity).toFixed(2)}%`
                );
            }

        } catch (error) {
            console.error("Candidate details error:", error);

            renderSkills("candidateModalMatchedSkills", []);
            renderSkills("candidateModalMissingSkills", []);

            alert("Unable to load candidate skills. Please try again.");
        }
    }


    // ==========================================
    // ANALYSIS HISTORY
    // ==========================================

    async function loadAnalysisHistory() {
        const analysisHistoryTable =
            document.getElementById("analysisHistoryTable");

        if (!analysisHistoryTable) return;

        showTableMessage(
            analysisHistoryTable,
            4,
            "Loading analysis history..."
        );

        try {
            const response = await fetch(
                `${API_URL}/api/analysis-history`,
                {
                    method: "GET",
                    headers: getAuthHeaders()
                }
            );

            const data = await getResponseData(response);

            if (!response.ok) {
                throw new Error(
                    data.detail || "Unable to load analysis history."
                );
            }

            const history = getArray(data, [
                "history",
                "sessions",
                "data"
            ]);

            analysisHistoryTable.innerHTML = "";

            if (history.length === 0) {
                showTableMessage(
                    analysisHistoryTable,
                    4,
                    "No analysis history found."
                );
                return;
            }

            history.forEach(item => {
                const row = document.createElement("tr");

                createCell(row, getValue(item, [
                    "job_title",
                    "title"
                ], "Not available"));

                createCell(row, getValue(item, [
                    "total_resumes",
                    "resume_count",
                    "total_files"
                ], 0));

                createCell(row, formatDate(getValue(item, [
                    "analysis_date",
                    "created_at",
                    "updated_at"
                ], null)));

                createCell(row, getValue(item, [
                    "status"
                ], "Not available"));

                analysisHistoryTable.appendChild(row);
            });

        } catch (error) {
            console.error("Analysis history error:", error);

            showTableMessage(
                analysisHistoryTable,
                4,
                "Unable to load analysis history. Please try again.",
                "text-danger"
            );
        }
    }


    // ==========================================
    // PROFILE
    // ==========================================

    async function loadProfile() {
        const profileName = document.getElementById("profileName");
        const profileEmail = document.getElementById("profileEmail");

        if (!profileName || !profileEmail) return;

        try {
            const response = await fetch(
                `${API_URL}/api/auth/me`,
                {
                    method: "GET",
                    headers: getAuthHeaders()
                }
            );

            const data = await getResponseData(response);

            if (!response.ok) {
                throw new Error(data.detail || "Unable to load profile.");
            }

            profileName.value = data.full_name || "";
            profileEmail.value = data.email || "";

        } catch (error) {
            console.error("Load profile error:", error);
            showProfileMessage(error.message, "error");
        }
    }

    function showProfileMessage(message, type = "info") {
        const profileMessage = document.getElementById("profileMessage");

        if (!profileMessage) return;

        profileMessage.textContent = message;
        profileMessage.className = `upload-message mb-3 ${type}`;
        profileMessage.hidden = false;
    }

    const profileForm = document.getElementById("profileForm");

    if (profileForm) {
        profileForm.addEventListener("submit", async function (event) {
            event.preventDefault();

            const profileName = document.getElementById("profileName");
            const profileEmail = document.getElementById("profileEmail");
            const updateProfileBtn =
                document.getElementById("updateProfileBtn");

            const fullName = profileName.value.trim();
            const email = profileEmail.value.trim();

            if (!fullName || !email) {
                showProfileMessage(
                    "Please enter your name and email address.",
                    "error"
                );
                return;
            }

            updateProfileBtn.disabled = true;
            updateProfileBtn.textContent = "Updating...";

            try {
                const response = await fetch(
                    `${API_URL}/api/auth/me`,
                    {
                        method: "PUT",
                        headers: {
                            ...getAuthHeaders(),
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({
                            full_name: fullName,
                            email: email
                        })
                    }
                );

                const data = await getResponseData(response);

                if (!response.ok) {
                    throw new Error(data.detail || "Profile update failed.");
                }

                currentUser = {
                    ...currentUser,
                    full_name: fullName,
                    email: email
                };

                document.getElementById("loggedInUser").textContent =
                    `Welcome, ${fullName}`;

                document.getElementById("sidebarUserName").textContent =
                    fullName;

                showProfileMessage(
                    data.message || "Profile updated successfully.",
                    "success"
                );

            } catch (error) {
                console.error("Profile update error:", error);
                showProfileMessage(error.message, "error");

            } finally {
                updateProfileBtn.disabled = false;
                updateProfileBtn.innerHTML =
                    '<i class="bi bi-check-circle"></i> Update Profile';
            }
        });
    }


    // ==========================================
    // CHANGE PASSWORD
    // ==========================================

    function showPasswordMessage(message, type = "info") {
        const passwordMessage =
            document.getElementById("passwordMessage");

        if (!passwordMessage) return;

        passwordMessage.textContent = message;
        passwordMessage.className = `upload-message mb-3 ${type}`;
        passwordMessage.hidden = false;
    }

    const changePasswordForm =
        document.getElementById("changePasswordForm");

    if (changePasswordForm) {
        changePasswordForm.addEventListener("submit", async function (event) {
            event.preventDefault();

            const currentPassword =
                document.getElementById("currentPassword").value;

            const newPassword =
                document.getElementById("newPassword").value;

            const confirmNewPassword =
                document.getElementById("confirmNewPassword").value;

            const changePasswordBtn =
                document.getElementById("changePasswordBtn");

            if (newPassword.length < 8) {
                showPasswordMessage(
                    "New password must contain at least 8 characters.",
                    "error"
                );
                return;
            }

            if (newPassword !== confirmNewPassword) {
                showPasswordMessage(
                    "New password and confirmation do not match.",
                    "error"
                );
                return;
            }

            changePasswordBtn.disabled = true;
            changePasswordBtn.textContent = "Updating...";

            try {
                const response = await fetch(
                    `${API_URL}/api/auth/change-password`,
                    {
                        method: "POST",
                        headers: {
                            ...getAuthHeaders(),
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({
                            current_password: currentPassword,
                            new_password: newPassword
                        })
                    }
                );

                const data = await getResponseData(response);

                if (!response.ok) {
                    throw new Error(data.detail || "Password update failed.");
                }

                changePasswordForm.reset();

                showPasswordMessage(
                    data.message || "Password changed successfully.",
                    "success"
                );

            } catch (error) {
                console.error("Change password error:", error);
                showPasswordMessage(error.message, "error");

            } finally {
                changePasswordBtn.disabled = false;
                changePasswordBtn.innerHTML =
                    '<i class="bi bi-shield-lock"></i> Change Password';
            }
        });
    }


    // ==========================================
    // BACKEND CONNECTION
    // ==========================================

    async function checkBackendConnection() {
        try {
            const response = await fetch(`${API_URL}/api/health`);

            if (!response.ok) {
                throw new Error("Backend connection failed.");
            }

            const data = await response.json();

            console.log("Backend connection:", data);

        } catch (error) {
            console.error("Backend connection failed:", error);
        }
    }


    // ==========================================
    // INITIAL PAGE LOADING
    // ==========================================

    currentScreeningFileIds = [];
    sessionAnalysisResults = [];
    sessionShortlistedCount = 0;

    updateSessionDashboardStats();
    updateSelectedFilesDisplay();

    checkBackendConnection();

});
