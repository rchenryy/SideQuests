// ==========================================
// CONFIGURATION
// ==========================================

// Get the main comment container and the form used to submit new comments.
const commentList = document.querySelector("#comment-list");
const commentForm = document.querySelector("#comment-form");

// Retrieve the logged-in user's information from the HTML data attributes.
// The user ID is converted to a string to ensure consistent comparisons.
const currentUserId = String(commentList.dataset.userId || "");
const currentUserName = commentList.dataset.userName || "";

// Retrieve the event ID from the hidden input in the comment form.
// This ID is sent to the server when creating comments and responses.
const eid = commentForm.querySelector('[name="eid"]').value;


// ==========================================
// AJAX HELPER
// ==========================================

/**
 * Sends an asynchronous HTTP request to the Flask server using fetch().
 *
 * @param {string} url - The URL of the Flask route.
 * @param {string} method - The HTTP method (POST, PUT or DELETE).
 * @param {Object} data - The form data to send with the request.
 *
 * Converts the supplied data into URL-encoded form data.
 * DELETE requests do not require a request body.
 *
 * Throws an error if the server returns an unsuccessful response.
 * Otherwise, returns the server's JSON response.
 */
async function sendRequest(url, method, data = {}) {
    const response = await fetch(url, {
        method,
        headers: {
            "Content-Type": "application/x-www-form-urlencoded"
        },
        body: method === "DELETE"
            ? undefined
            : new URLSearchParams(data)
    });

    if (!response.ok) {
        throw new Error(`Request failed: ${response.status}`);
    }

    return response.json();
}


// ==========================================
// ELEMENT HELPERS
// ==========================================

/**
 * Dynamically creates a button element.
 *
 * @param {string} text - The text displayed on the button.
 * @param {string} className - The CSS class assigned to the button.
 * @param {string} type - The button type (defaults to "button").
 *
 * Returns the newly created button so it can be added to the page.
 */
function createButton(text, className, type = "button") {
    const button = document.createElement("button");
    button.type = type;
    button.className = className;
    button.textContent = text;
    return button;
}

/**
 * Creates a form for editing an existing comment or response.
 *
 * @param {string} type - Specifies whether the form edits a comment or response.
 * @param {string} value - The existing text to display in the input.
 *
 * The form includes Save, Cancel and Delete buttons.
 * The type is used to assign the appropriate CSS classes and input name.
 */
function createEditForm(type, value) {
    const form = document.createElement("form");
    form.className = `edit-${type}-form`;

    const input = document.createElement("input");
    input.type = "text";
    input.name = type;
    input.value = value;
    input.required = true;

    const save = createButton("Save", "", "submit");
    const cancel = createButton("Cancel", "cancel-edit");
    const remove = createButton("Delete", "delete-btn");

    // Store the content type on the Delete button so the correct
    // Flask route can be selected when the button is clicked.
    remove.dataset.type = type;

    form.append(input, save, cancel, remove);

    return form;
}


// ==========================================
// CREATE COMMENT
// ==========================================

/**
 * Dynamically creates a comment element and its associated controls.
 *
 * @param {number|string} cid - The ID of the newly created comment.
 * @param {string} text - The comment content.
 * @param {number|string} userId - The ID of the comment's author.
 *
 * Stores the comment ID and author ID as data attributes.
 * Also creates a Respond button, a response form and a container
 * where responses will be displayed.
 */
function createCommentElement(cid, text, userId) {
    const div = document.createElement("div");

    div.className = "comment";
    div.dataset.cid = cid;
    div.dataset.userId = userId;

    const name = document.createElement("p");
    name.className = "comment-name";
    name.textContent = currentUserName;

    const paragraph = document.createElement("p");
    paragraph.className = "comment-text";
    paragraph.textContent = text;

    const responses = document.createElement("div");
    responses.className = "responses";
    responses.hidden = true;

    div.append(
        name,
        paragraph,
        createButton("Respond", "toggle-response-form"),
        createResponseForm(),
        responses
    );

    return div;
}


// ==========================================
// CREATE RESPONSE
// ==========================================

/**
 * Dynamically creates a response element.
 *
 * @param {number|string} rid - The ID of the newly created response.
 * @param {string} text - The response content.
 * @param {number|string} userId - The ID of the response's author.
 *
 * Stores the response ID and author ID as data attributes.
 * Returns the response element so it can be added to its parent comment.
 */
function createResponseElement(rid, text, userId) {
    const response = document.createElement("div");

    response.className = "response";
    response.dataset.rid = rid;
    response.dataset.userId = userId;

    const name = document.createElement("p");
    name.className = "response-name";
    name.textContent = currentUserName;

    const paragraph = document.createElement("p");
    paragraph.className = "response-text";
    paragraph.textContent = text;

    response.append(name, paragraph);

    return response;
}


// ==========================================
// RESPONSE FORM
// ==========================================

/**
 * Creates a hidden form for submitting a response to a comment.
 *
 * The form contains a textarea and a submit button.
 * It is initially hidden and becomes visible when the user
 * clicks the Respond button.
 *
 * Returns the completed form element.
 */
function createResponseForm() {
    const form = document.createElement("form");
    form.className = "response-form";
    form.hidden = true;

    const label = document.createElement("label");
    label.htmlFor = "response";
    label.textContent = "Your Response";

    const textarea = document.createElement("textarea");
    textarea.name = "response";
    textarea.id = "response";
    textarea.required = true;

    form.append(
        label,
        textarea,
        createButton("Post Response", "", "submit")
    );

    return form;
}


// ==========================================
// INLINE EDITING
// ==========================================

/**
 * Replaces the displayed comment or response text with an edit form.
 *
 * @param {HTMLElement} element - The comment or response container.
 * @param {string} type - Specifies whether a comment or response is edited.
 *
 * Prevents multiple edit forms from being created for the same element.
 * Hides the existing text and places the edit form in its position.
 * Automatically focuses the input field to allow immediate editing.
 */
function startEditing(element, type) {
    if (element.querySelector(`.edit-${type}-form`)) return;

    const textElement = element.querySelector(`.${type}-text`);
    if (!textElement) return;

    const form = createEditForm(type, textElement.textContent);

    textElement.hidden = true;
    textElement.after(form);

    form.querySelector("input").focus();
}


// ==========================================
// DOUBLE-CLICK TO EDIT COMMENTS & RESPONSES
// ==========================================

// Uses event delegation on the comment container so that both
// existing and dynamically created comments/responses can be edited.
// Editing is only allowed when the logged-in user is the author.

commentList.addEventListener("dblclick", e => {

    // Check whether the user double-clicked on comment or response text.
    const text = e.target.closest(
        ".comment-text, .response-text"
    );

    if (!text) return;
    const isComment = text.classList.contains("comment-text");

    // Find the parent comment or response containing the selected text.
    const element = text.closest(
        isComment ? ".comment" : ".response"
    );

    if (!element) return;

    // Only allow the author of the content to edit it.
    if (
        !currentUserId ||
        String(element.dataset.userId) !== currentUserId
    ) {
        return;
    }

    // Display the appropriate edit form.
    startEditing(
        element,
        isComment ? "comment" : "response"
    );

});


// ==========================================
// SAVE INLINE EDITS
// ==========================================

// Listen for form submissions within the comment container.
// Event delegation allows this to work with edit forms created dynamically.

commentList.addEventListener("submit", async e => {
    const form = e.target;

    // Ignore submissions that are not comment or response edit forms.
    if (!form.matches(".edit-comment-form, .edit-response-form")) {
        return;
    }

    e.preventDefault();

    // Identify which type of content is being edited.
    const isComment = form.classList.contains("edit-comment-form");
    const type = isComment ? "comment" : "response";

    const element = form.closest(isComment ? ".comment" : ".response");

    // Retrieve the appropriate comment or response ID.
    const id = isComment
        ? element.dataset.cid
        : element.dataset.rid;

    // Ensure the content has a valid ID before sending the request.
    if (!id || id === "undefined") {
        console.error(`Missing ${type} ID:`, element);
        alert(`Cannot edit: missing ${type} ID.`);
        return;
    }

    // Verify that the logged-in user owns the content.
    if (element.dataset.userId !== currentUserId) return;

    const input = form.querySelector("input");
    const newText = input.value.trim();

    // Do not submit empty or whitespace-only content.
    if (!newText) return;

    // Disable the Save button to prevent repeated submissions.
    const saveButton = form.querySelector('[type="submit"]');
    saveButton.disabled = true;

    try {
        // Send a PUT request to the appropriate Flask route.
        // The server updates the content in the database.
        await sendRequest(`/${type}/${id}`, "PUT", {
            [type]: newText
        });

        // Update the displayed text without reloading the page.
        const textElement = element.querySelector(`.${type}-text`);

        textElement.textContent = newText;
        textElement.hidden = false;

        // Remove the edit form once the update succeeds.
        form.remove();

    } catch (error) {
        // Display an error if the database update fails.
        alert(`Unable to edit ${type}.`);
        console.error(error);

    } finally {
        // Re-enable the Save button after the request finishes.
        saveButton.disabled = false;
    }
});


// ==========================================
// CANCEL EDITING
// ==========================================

// Uses event delegation to handle Cancel buttons in dynamically
// created edit forms. Restores the original text without saving changes.

commentList.addEventListener("click", e => {
    if (!e.target.matches(".cancel-edit")) return;

    const form = e.target.closest("form");
    const isComment = form.classList.contains("edit-comment-form");

    const element = form.closest(isComment ? ".comment" : ".response");
    const type = isComment ? "comment" : "response";

    // Make the original text visible again and remove the edit form.
    element.querySelector(`.${type}-text`).hidden = false;

    form.remove();
});


// ==========================================
// CREATE COMMENT
// POST /comments
// ==========================================

// Handles new comment submissions without refreshing the page.
// Sends the comment and associated event ID to the Flask backend.

commentForm.addEventListener("submit", async e => {
    e.preventDefault();

    const input = commentForm.querySelector('[name="comment"]');
    const text = input.value.trim();

    // Prevent empty comments from being submitted.
    if (!text) return;

    try {
        // Send a POST request to create the comment in the database.
        // The server returns the ID of the newly created comment.
        const result = await sendRequest("/comments", "POST", {
            eid,
            comment: text
        });

        // Add the new comment to the page using the returned comment ID.
        commentList.appendChild(
            createCommentElement(result.cid, text, currentUserId)
        );

        // Clear the input field after successful submission.
        input.value = "";

    } catch (error) {
        alert("Unable to post comment.");
        console.error(error);
    }
});


// ==========================================
// CREATE RESPONSE
// POST /responses
// ==========================================

// Handles response submissions using event delegation.
// Each response is associated with the event ID and the comment
// it belongs to. The page is updated without a full reload.

commentList.addEventListener("submit", async e => {
    const form = e.target;

    // Only handle submissions from response forms.
    if (!form.matches(".response-form")) return;

    e.preventDefault();

    // Find the parent comment and retrieve its ID.
    const comment = form.closest(".comment");
    const cid = comment.dataset.cid;

    const input = form.querySelector('[name="response"]');
    const text = input.value.trim();

    // Prevent empty responses from being submitted.
    if (!text) return;

    try {
        // Send a POST request to save the response in the database.
        // The server returns the ID of the newly created response.
        const result = await sendRequest("/responses", "POST", {
            eid,
            cid,
            response: text
        });

        // Find the response container belonging to this comment.
        const responses = comment.querySelector(".responses");

        // Add the newly created response to the page.
        responses.appendChild(
            createResponseElement(result.rid, text, currentUserId)
        );

        // Clear and hide the response form after successful submission.
        input.value = "";
        form.hidden = true;
        responses.hidden = false;

        // Create the Show/Hide Responses button if it does not exist.
        let toggleButton = comment.querySelector(".toggle-responses");

        if (!toggleButton) {
            toggleButton = createButton("", "toggle-responses");
            comment.insertBefore(toggleButton, responses);
        }

        // Display the updated response list.
        toggleButton.hidden = false;
        toggleButton.textContent = "Hide Responses";

        // Reset the Respond button text.
        comment.querySelector(".toggle-response-form").textContent = "Respond";

    } catch (error) {
        alert("Unable to post response.");
        console.error(error);
    }
});


// ==========================================
// DELETE COMMENTS AND RESPONSES
// ==========================================

// Handles deletion of comments and responses.
// Event delegation allows Delete buttons in dynamically created
// edit forms to use the same event listener.
//
// Before deleting, the script checks ownership and asks the user
// to confirm the action. Successful deletions update the page
// without requiring a full page refresh.

commentList.addEventListener("click", async e => {
    const button = e.target.closest(".delete-btn");

    if (!button) return;

    // Determine whether the user is deleting a comment or response.
    const type = button.dataset.type;

    if (type === "comment") {
        const comment = button.closest(".comment");

        // Only the author can delete their comment.
        if (comment.dataset.userId !== currentUserId) return;

        // Confirm deletion because all responses belonging to the
        // comment will also be removed.
        if (!confirm("Delete this comment and its responses?")) return;

        try {
            // Send a DELETE request to the Flask comment route.
            await sendRequest(`/comment/${comment.dataset.cid}`, "DELETE");

            // Remove the comment and its responses from the page.
            comment.remove();

        } catch (error) {
            alert("Unable to delete comment.");
            console.error(error);
        }

    } else if (type === "response") {
        const response = button.closest(".response");
        const comment = response.closest(".comment");

        // Only the author can delete their response.
        if (response.dataset.userId !== currentUserId) return;

        if (!confirm("Delete this response?")) return;

        try {
            // Send a DELETE request to the Flask response route.
            await sendRequest(`/response/${response.dataset.rid}`, "DELETE");

            // Remove the deleted response from the page.
            response.remove();

            // Check how many responses remain under this comment.
            const remaining = comment.querySelectorAll(".responses .response").length;
            const toggleButton = comment.querySelector(".toggle-responses");

            // Hide the response list and its toggle button if no responses remain.
            if (remaining === 0) {
                toggleButton.hidden = true;
                comment.querySelector(".responses").hidden = true;
            }

        } catch (error) {
            alert("Unable to delete response.");
            console.error(error);
        }
    }
});


// ==========================================
// TOGGLE RESPONSES AND FORMS
// ==========================================

// Handles the Show/Hide Responses and Respond buttons.
// Allows users to expand or collapse response lists and show or hide
// the form used to submit a new response.
//
// Event delegation means the same listener works for comments
// that are added dynamically after the page initially loads.

commentList.addEventListener("click", e => {
    const comment = e.target.closest(".comment");
    if (!comment) return;

    // Toggle the visibility of the responses belonging to this comment.
    if (e.target.matches(".toggle-responses")) {
        const responses = comment.querySelector(".responses");
        responses.hidden = !responses.hidden;

        // Update the button text to reflect the current visibility.
        e.target.textContent = responses.hidden
        ? "Show Responses"
        : "Hide Responses";
    }

    // Toggle the response submission form.
    if (e.target.matches(".toggle-response-form")) {
        const form = comment.querySelector(".response-form");
        form.hidden = !form.hidden;

        // Change the button text depending on whether the form is visible.
        e.target.textContent = form.hidden
        ? "Respond"
        : "Cancel";
    }
});
