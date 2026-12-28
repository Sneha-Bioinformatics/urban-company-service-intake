// =============================================
// URBAN COMPANY SERVICE REQUEST DASHBOARD
// Frontend API integration
// =============================================

const API_BASE = "";

// Pagination settings
const PAGE_SIZE = 10;
let currentPage = 0;
let totalRequests = 0;


// =============================================
// 1. DOM ELEMENTS
// =============================================

const requestForm = document.getElementById("request-form");

const customerIdInput = document.getElementById("customer-id");
const pinCodeInput = document.getElementById("pin-code");
const messageInput = document.getElementById("message");

const saveButton = document.getElementById("save-btn");
const loadingMessage = document.getElementById("loading");
const errorBox = document.getElementById("error-box");
const successBox = document.getElementById("success-box");

const triageButton = document.getElementById("triage-btn");
const triageMessageInput = document.getElementById("triage-message");
const triageResult = document.getElementById("triage-result");

const resultCategory = document.getElementById("result-category");
const resultPriority = document.getElementById("result-priority");
const resultReply = document.getElementById("result-reply");
const resultProvider = document.getElementById("result-provider");

const requestsList = document.getElementById("requests-list");
const statusFilter = document.getElementById("status-filter");

const refreshButton = document.getElementById("refresh-btn");
const previousButton = document.getElementById("previous-btn");
const nextButton = document.getElementById("next-btn");


// =============================================
// 2. HELPER FUNCTIONS
// =============================================

// Display error message
function showError(message) {
    errorBox.textContent = message;
    errorBox.hidden = false;
    successBox.hidden = true;
}


// Display success message
function showSuccess(message) {
    successBox.textContent = message;
    successBox.hidden = false;
    errorBox.hidden = true;
}


// Hide messages
function clearMessages() {
    errorBox.hidden = true;
    successBox.hidden = true;
}


// Convert API errors into readable messages
async function getErrorMessage(response) {
    try {
        const data = await response.json();

        if (typeof data.detail === "string") {
            return data.detail;
        }

        if (Array.isArray(data.detail)) {
            return data.detail
                .map(item => item.msg || "Invalid input")
                .join(", ");
        }

        return "Something went wrong.";
    } catch {
        return "Unable to process the request.";
    }
}


// Safely create text elements
function createTextCell(value) {
    const cell = document.createElement("td");
    cell.textContent = value ?? "-";
    return cell;
}


// =============================================
// 3. NAVIGATION
// =============================================

function scrollToSection(sectionId) {
    const section = document.getElementById(sectionId);

    if (section) {
        section.scrollIntoView({
            behavior: "smooth"
        });
    }
}

window.scrollToSection = scrollToSection;


// Highlight the selected navigation item
document.querySelectorAll(".nav-link").forEach(link => {

    link.addEventListener("click", function () {

        document.querySelectorAll(".nav-link")
            .forEach(item => item.classList.remove("active"));

        this.classList.add("active");

    });

});


// =============================================
// 4. CREATE SERVICE REQUEST
// =============================================

requestForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    clearMessages();

    const customerId = customerIdInput.value.trim();
    const pinCode = pinCodeInput.value.trim();
    const message = messageInput.value.trim();

    // Frontend validation
    if (!customerId || !pinCode || !message) {
        showError("Please complete all required fields.");
        return;
    }

    if (!/^[1-9][0-9]{5}$/.test(pinCode)) {
        showError("PIN code must contain exactly six digits and cannot start with zero.");
        return;
    }

    if (message.length < 5 || message.length > 500) {
        showError("Message must contain between 5 and 500 characters.");
        return;
    }

    const requestData = {
        customer_id: customerId,
        pin_code: pinCode,
        message: message
    };

    try {

        loadingMessage.hidden = false;
        saveButton.disabled = true;
        saveButton.textContent = "Submitting...";

        const response = await fetch(`${API_BASE}/requests`, {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(requestData)
        });

        if (!response.ok) {
            throw new Error(await getErrorMessage(response));
        }

        const result = await response.json();

        // Reset the form before showing success.
        // The reset event clears old messages.
        requestForm.reset();

        currentPage = 0;

        await loadDashboard();
        await loadRequests();

        // Show success after refreshing the dashboard.
        showSuccess(
            `Request #${result.id} created successfully!`
        );

    } catch (error) {

        showError(error.message);

    } finally {

        loadingMessage.hidden = true;
        saveButton.disabled = false;
        saveButton.textContent = "Submit Request";

    }

});


// Clear previous messages when form is reset
requestForm.addEventListener("reset", function () {
    clearMessages();
});


// =============================================
// 5. AI TRIAGE
// =============================================

triageButton.addEventListener("click", async function () {

    const message = triageMessageInput.value.trim();

    clearMessages();
    triageResult.hidden = true;

    if (message.length < 5 || message.length > 500) {
        showError("Enter a message between 5 and 500 characters.");
        return;
    }

    try {

        triageButton.disabled = true;
        triageButton.textContent = "Analysing...";

        const response = await fetch(`${API_BASE}/triage`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                message: message
            })

        });

        if (!response.ok) {
            throw new Error(await getErrorMessage(response));
        }

        const data = await response.json();

        resultCategory.textContent = data.category.replaceAll("_", " ");
        resultPriority.textContent = data.priority;
        resultReply.textContent = data.draft_reply;
        resultProvider.textContent = `AI Provider: ${data.provider}`;

        triageResult.hidden = false;

    } catch (error) {

        showError(error.message);

    } finally {

        triageButton.disabled = false;
        triageButton.textContent = "✦ Analyse Request";

    }

});


// =============================================
// 6. LOAD DASHBOARD STATISTICS
// =============================================

async function loadDashboard() {

    try {

        const response = await fetch(
            `${API_BASE}/requests?limit=100&offset=0`
        );

        if (!response.ok) {
            throw new Error("Unable to load dashboard statistics.");
        }

        const firstPage = await response.json();

        const allRequests = [...firstPage.items];

        // Retrieve further pages for accurate statistics
        for (
            let offset = 100;
            offset < firstPage.total;
            offset += 100
        ) {

            const pageResponse = await fetch(
                `${API_BASE}/requests?limit=100&offset=${offset}`
            );

            if (!pageResponse.ok) {
                throw new Error("Unable to load all request statistics.");
            }

            const pageData = await pageResponse.json();

            allRequests.push(...pageData.items);
        }

        const openCount = allRequests.filter(
            request => request.status === "open"
        ).length;

        const progressCount = allRequests.filter(
            request => request.status === "in_progress"
        ).length;

        const doneCount = allRequests.filter(
            request => request.status === "done"
        ).length;

        document.getElementById("total-count").textContent =
            firstPage.total;

        document.getElementById("open-count").textContent =
            openCount;

        document.getElementById("progress-count").textContent =
            progressCount;

        document.getElementById("done-count").textContent =
            doneCount;

    } catch (error) {

        console.error("Dashboard error:", error);

    }

}


// =============================================
// 7. LOAD SERVICE REQUESTS
// =============================================

async function loadRequests() {

    requestsList.innerHTML = `
        <tr>
            <td colspan="7" class="empty-state">
                Loading service requests...
            </td>
        </tr>
    `;

    const offset = currentPage * PAGE_SIZE;

    try {

        const response = await fetch(
            `${API_BASE}/requests?limit=${PAGE_SIZE}&offset=${offset}`
        );

        if (!response.ok) {
            throw new Error("Unable to retrieve service requests.");
        }

        const data = await response.json();

        totalRequests = data.total;

        requestsList.innerHTML = "";

        const selectedStatus = statusFilter.value;

        const filteredRequests = data.items.filter(request => {

            return selectedStatus === "all" ||
                request.status === selectedStatus;

        });

        if (filteredRequests.length === 0) {

            requestsList.innerHTML = `
                <tr>
                    <td colspan="7" class="empty-state">
                        No matching requests found.
                    </td>
                </tr>
            `;

        } else {

            filteredRequests.forEach(request => {

                const row = document.createElement("tr");

                row.appendChild(createTextCell(`#${request.id}`));
                row.appendChild(createTextCell(request.customer_id));

                const messageCell = createTextCell(request.message);
                messageCell.style.maxWidth = "230px";
                row.appendChild(messageCell);

                row.appendChild(
                    createTextCell(
                        request.category
                            ? request.category.replaceAll("_", " ")
                            : "-"
                    )
                );

                const priorityCell = document.createElement("td");

                if (request.priority) {

                    const priorityBadge = document.createElement("span");

                    priorityBadge.className =
                        `priority-badge priority-${request.priority}`;

                    priorityBadge.textContent = request.priority;

                    priorityCell.appendChild(priorityBadge);

                } else {

                    priorityCell.textContent = "-";

                }

                row.appendChild(priorityCell);


                // Status badge
                const statusCell = document.createElement("td");

                const statusBadge = document.createElement("span");

                statusBadge.className =
                    `status-badge status-${request.status}`;

                statusBadge.textContent =
                    request.status.replaceAll("_", " ");

                statusCell.appendChild(statusBadge);

                row.appendChild(statusCell);


                // Status update dropdown
                const actionCell = document.createElement("td");

                const statusSelect = document.createElement("select");

                statusSelect.className = "table-status-select";

                const statuses = [
                    { value: "open", label: "Open" },
                    { value: "in_progress", label: "In Progress" },
                    { value: "done", label: "Done" }
                ];

                statuses.forEach(status => {

                    const option = document.createElement("option");

                    option.value = status.value;
                    option.textContent = status.label;

                    if (status.value === request.status) {
                        option.selected = true;
                    }

                    statusSelect.appendChild(option);

                });

                statusSelect.addEventListener("change", async function () {

                    const newStatus = this.value;

                    this.disabled = true;

                    try {

                        const updateResponse = await fetch(
                            `${API_BASE}/requests/${request.id}`,
                            {

                                method: "PUT",

                                headers: {
                                    "Content-Type": "application/json"
                                },

                                body: JSON.stringify({
                                    status: newStatus
                                })

                            }
                        );

                        if (!updateResponse.ok) {
                            throw new Error(
                                await getErrorMessage(updateResponse)
                            );
                        }

                        showSuccess(
                            `Request #${request.id} updated successfully.`
                        );

                        await loadDashboard();
                        await loadRequests();

                    } catch (error) {

                        showError(error.message);

                        // Restore previous value
                        this.value = request.status;

                        this.disabled = false;

                    }

                });

                actionCell.appendChild(statusSelect);

                row.appendChild(actionCell);

                requestsList.appendChild(row);

            });

        }

        // Update pagination
        const totalPages = Math.max(
            1,
            Math.ceil(totalRequests / PAGE_SIZE)
        );

        document.getElementById("page-info").textContent =
            `Page ${currentPage + 1} of ${totalPages}`;

        previousButton.disabled = currentPage === 0;

        nextButton.disabled =
            (currentPage + 1) * PAGE_SIZE >= totalRequests;

    } catch (error) {

        requestsList.innerHTML = `
            <tr>
                <td colspan="7" class="empty-state">
                    Unable to load requests. Please refresh.
                </td>
            </tr>
        `;

        showError(error.message);

    }

}


// =============================================
// 8. PAGINATION
// =============================================

previousButton.addEventListener("click", async function () {

    if (currentPage > 0) {

        currentPage--;

        await loadRequests();

    }

});


nextButton.addEventListener("click", async function () {

    if ((currentPage + 1) * PAGE_SIZE < totalRequests) {

        currentPage++;

        await loadRequests();

    }

});


// =============================================
// 9. FILTER REQUESTS
// =============================================

statusFilter.addEventListener("change", function () {

    currentPage = 0;

    loadRequests();

});


// =============================================
// 10. REFRESH DASHBOARD
// =============================================

refreshButton.addEventListener("click", async function () {

    refreshButton.disabled = true;
    refreshButton.textContent = "Refreshing...";

    await loadDashboard();
    await loadRequests();

    refreshButton.disabled = false;
    refreshButton.textContent = "↻ Refresh";

});


// =============================================
// 11. INITIALISE APPLICATION
// =============================================

async function initialiseDashboard() {

    await loadDashboard();
    await loadRequests();

}


// Start the application
initialiseDashboard();