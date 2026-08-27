const API_BASE_URL = "";

let currentDocumentId = null;


// ============================================================================
// DOM ELEMENTS
// ============================================================================

const fileInput = document.getElementById("pdf-file");
const dropZone = document.getElementById("drop-zone");

const selectedFileContainer =
    document.getElementById("selected-file-container");

const selectedFile =
    document.getElementById("selected-file");

const uploadButton =
    document.getElementById("upload-button");

const uploadStatus =
    document.getElementById("upload-status");

const documentInfo =
    document.getElementById("document-info");

const documentName =
    document.getElementById("document-name");

const documentStatus =
    document.getElementById("document-status");

const questionInput =
    document.getElementById("question");

const askButton =
    document.getElementById("ask-button");

const answerContainer =
    document.getElementById("answer-container");

const answerElement =
    document.getElementById("answer");

const sourcesContainer =
    document.getElementById("sources-container");

const sourcesElement =
    document.getElementById("sources");


// ============================================================================
// FILE SELECTION
// ============================================================================

fileInput.addEventListener("change", () => {

    const file = fileInput.files[0];

    if (!file) {
        resetFileSelection();
        return;
    }

    if (!isPdf(file)) {

        showUploadStatus(
            "Only PDF files are supported.",
            "error"
        );

        resetFileSelection();

        return;
    }

    displaySelectedFile(file);

});


// ============================================================================
// DRAG & DROP
// ============================================================================

dropZone.addEventListener("dragover", (event) => {

    event.preventDefault();

    dropZone.classList.add(
        "border-slate-400",
        "bg-slate-900"
    );

});


dropZone.addEventListener("dragleave", () => {

    dropZone.classList.remove(
        "border-slate-400",
        "bg-slate-900"
    );

});


dropZone.addEventListener("drop", (event) => {

    event.preventDefault();

    dropZone.classList.remove(
        "border-slate-400",
        "bg-slate-900"
    );


    const file = event.dataTransfer.files[0];

    if (!file) {
        return;
    }


    if (!isPdf(file)) {

        showUploadStatus(
            "Only PDF files are supported.",
            "error"
        );

        return;
    }


    // Use DataTransfer so the selected file
    // is also available to the upload handler.

    const dataTransfer = new DataTransfer();

    dataTransfer.items.add(file);

    fileInput.files = dataTransfer.files;

    displaySelectedFile(file);

});


// ============================================================================
// UPLOAD DOCUMENT
// ============================================================================

uploadButton.addEventListener("click", async () => {

    const file = fileInput.files[0];

    if (!file) {
        return;
    }


    uploadButton.disabled = true;

    uploadButton.textContent = "Processing...";


    showUploadStatus(
        "Processing document. This may take a moment.",
        "info"
    );


    setDocumentStatus("PROCESSING");


    try {

        const formData = new FormData();

        formData.append("file", file);


        const response = await fetch(
            `${API_BASE_URL}/api/documents`,
            {
                method: "POST",
                body: formData
            }
        );


        const data = await response.json();


        if (!response.ok) {

            throw new Error(
                data.detail || "Document upload failed."
            );

        }


        // ------------------------------------------------------------
        // Store document ID
        // ------------------------------------------------------------

        currentDocumentId = data.document_id;


        // ------------------------------------------------------------
        // Document information
        // ------------------------------------------------------------

        documentInfo.classList.remove("hidden");

        documentName.textContent = data.filename;

        setDocumentStatus(data.status);


        // ------------------------------------------------------------
        // Success state
        // ------------------------------------------------------------

        showUploadStatus(
            "Document processed successfully. You can now ask questions.",
            "success"
        );


        askButton.disabled = false;


    } catch (error) {

        console.error(
            "DOCUMENT UPLOAD ERROR:",
            error
        );


        currentDocumentId = null;

        setDocumentStatus("FAILED");


        showUploadStatus(
            error.message || "Document processing failed.",
            "error"
        );


    } finally {

        uploadButton.textContent = "Upload & Process";


        if (!currentDocumentId) {
            uploadButton.disabled = false;
        }

    }

});


// ============================================================================
// ASK QUESTION
// ============================================================================

askButton.addEventListener("click", async () => {

    const question =
        questionInput.value.trim();


    if (!currentDocumentId) {

        showUploadStatus(
            "Please upload a document first.",
            "error"
        );

        return;
    }


    if (!question) {
        return;
    }


    askButton.disabled = true;

    askButton.textContent = "Thinking...";


    answerContainer.classList.add("hidden");

    sourcesContainer.classList.add("hidden");


    try {

        const response = await fetch(
            `${API_BASE_URL}/api/documents/${currentDocumentId}/query`,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    question: question
                })
            }
        );


        const data = await response.json();


        if (!response.ok) {

            throw new Error(
                data.detail ||
                "Failed to answer the question."
            );

        }


        // ------------------------------------------------------------
        // Render answer
        // ------------------------------------------------------------

        renderAnswer(data.answer);


        // ------------------------------------------------------------
        // Render sources
        // ------------------------------------------------------------

        renderSources(data.sources);


    } catch (error) {

        console.error(
            "QUERY ERROR:",
            error
        );


        answerElement.textContent =
            `Error: ${error.message}`;

        answerContainer.classList.remove(
            "hidden"
        );


    } finally {

        askButton.disabled = false;

        askButton.textContent =
            "Ask Question";

    }

});


// ============================================================================
// RENDER ANSWER
// ============================================================================

function renderAnswer(markdown) {

    const renderedMarkdown =
        marked.parse(markdown);


    const sanitizedHtml =
        DOMPurify.sanitize(
            renderedMarkdown
        );


    answerElement.innerHTML =
        sanitizedHtml;


    answerContainer.classList.remove(
        "hidden"
    );

}


// ============================================================================
// RENDER SOURCES
// ============================================================================

function renderSources(sources) {

    sourcesElement.innerHTML = "";


    if (!sources || sources.length === 0) {

        sourcesContainer.classList.add(
            "hidden"
        );

        return;
    }


    sources.forEach((source) => {

        const card =
            document.createElement("div");


        card.className =
            "rounded-xl border border-slate-800 " +
            "bg-slate-950 p-4";


        const header =
            document.createElement("div");


        header.className =
            "flex flex-col gap-1 sm:flex-row " +
            "sm:items-center sm:justify-between";


        const sourceNumber =
            document.createElement("span");


        sourceNumber.className =
            "text-xs font-semibold tracking-wider " +
            "text-slate-500";


        sourceNumber.textContent =
            `SOURCE ${String(source.rank).padStart(2, "0")}`;


        const page =
            document.createElement("span");


        page.className =
            "text-xs font-medium text-slate-500";


        page.textContent =
            formatPage(source);


        header.appendChild(
            sourceNumber
        );

        header.appendChild(
            page
        );


        const section =
            document.createElement("p");


        section.className =
            "mt-3 text-sm font-medium leading-6 " +
            "text-slate-300";


        section.textContent =
            source.section ||
            "Unknown section";


        card.appendChild(header);

        card.appendChild(section);


        sourcesElement.appendChild(card);

    });


    sourcesContainer.classList.remove(
        "hidden"
    );

}


// ============================================================================
// SOURCE PAGE FORMATTING
// ============================================================================

function formatPage(source) {

    if (
        source.page_start &&
        source.page_end &&
        source.page_start !== source.page_end
    ) {

        return `PAGES ${source.page_start}–${source.page_end}`;

    }


    if (source.page_start) {

        return `PAGE ${source.page_start}`;

    }


    return "PAGE N/A";

}


// ============================================================================
// DOCUMENT STATUS
// ============================================================================

function setDocumentStatus(status) {

    documentStatus.textContent =
        status;


    documentStatus.className =
        "w-fit rounded-full px-3 py-1 " +
        "text-xs font-semibold";


    switch (status) {

        case "READY":

            documentStatus.classList.add(
                "bg-green-900/40",
                "text-green-400"
            );

            break;


        case "PROCESSING":

            documentStatus.classList.add(
                "bg-yellow-900/40",
                "text-yellow-400"
            );

            break;


        case "FAILED":

            documentStatus.classList.add(
                "bg-red-900/40",
                "text-red-400"
            );

            break;


        default:

            documentStatus.classList.add(
                "bg-slate-800",
                "text-slate-400"
            );

    }

}


// ============================================================================
// UPLOAD STATUS
// ============================================================================

function showUploadStatus(message, type) {

    uploadStatus.classList.remove(
        "hidden"
    );


    uploadStatus.textContent =
        message;


    uploadStatus.className =
        "mt-4 rounded-lg border p-4 text-sm";


    if (type === "success") {

        uploadStatus.classList.add(
            "border-green-900",
            "bg-green-950/40",
            "text-green-400"
        );

    } else if (type === "error") {

        uploadStatus.classList.add(
            "border-red-900",
            "bg-red-950/40",
            "text-red-400"
        );

    } else {

        uploadStatus.classList.add(
            "border-slate-800",
            "bg-slate-950",
            "text-slate-400"
        );

    }

}


// ============================================================================
// FILE HELPERS
// ============================================================================

function isPdf(file) {

    return (
        file.type === "application/pdf" ||
        file.name.toLowerCase().endsWith(".pdf")
    );

}


function displaySelectedFile(file) {

    selectedFile.textContent =
        file.name;


    selectedFileContainer.classList.remove(
        "hidden"
    );

    selectedFileContainer.classList.add(
        "flex"
    );


    uploadButton.disabled = false;


    uploadStatus.classList.add(
        "hidden"
    );

}


function resetFileSelection() {

    fileInput.value = "";

    selectedFile.textContent = "";

    selectedFileContainer.classList.add(
        "hidden"
    );

    selectedFileContainer.classList.remove(
        "flex"
    );

    uploadButton.disabled = true;

}