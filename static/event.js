
// ==========================================
// CONFIGURATION
// ==========================================

const commentList = document.querySelector("#comment-list");
const commentForm = document.querySelector("#comment-form");

const currentUserId = String(commentList.dataset.userId || "");
const currentUserName = commentList.dataset.userName || "";

const eid = commentForm.querySelector('[name="eid"]').value;


// ==========================================
// AJAX HELPER
// ==========================================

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

function createButton(text, className, type = "button") {
    const button = document.createElement("button");
    button.type = type;
    button.className = className;
    button.textContent = text;
    return button;
}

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

    remove.dataset.type = type;

    form.append(input, save, cancel, remove);

    return form;
}


// ==========================================
// CREATE COMMENT
// ==========================================

function createCommentElement(cid, text, userId) {
    const article = document.createElement("article");

    article.className = "comment";
    article.dataset.cid = cid;
    article.dataset.userId = userId;

    const name = document.createElement("p");
    name.className = "comment-name";
    name.textContent = currentUserName;

    const paragraph = document.createElement("p");
    paragraph.className = "comment-text";
    paragraph.textContent = text;

    const responses = document.createElement("div");
    responses.className = "responses";
    responses.hidden = true;

    article.append(
        name,
        paragraph,
        createButton("Respond", "toggle-response-form"),
        createResponseForm(),
        responses
    );

    return article;
}


// ==========================================
// CREATE RESPONSE
// ==========================================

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

function startEditing(element, type) {
    if (element.querySelector(`.edit-${type}-form`)) return;

    const textElement = element.querySelector(`.${type}-text`);
    if (!textElement) return;

    const form = createEditForm(type, textElement.textContent);

    textElement.hidden = true;
    textElement.after(form);

    form.querySelector("input").focus();
}


// Double-click comments and responses

// ==========================================
// DOUBLE-CLICK TO EDIT COMMENTS & RESPONSES
// ==========================================

commentList.addEventListener("dblclick", e => {

    const text = e.target.closest(
        ".comment-text, .response-text"
    );

    if (!text) return;
    const isComment = text.classList.contains("comment-text");

    const element = text.closest(
        isComment ? ".comment" : ".response"
    );

    if (!element) return;
    // Only allow the author to edit
    if (
        !currentUserId ||
        String(element.dataset.userId) !== currentUserId
    ) {
        return;
    }
    startEditing(
        element,
        isComment ? "comment" : "response"
    );

});

// ==========================================
// SAVE INLINE EDITS
// ==========================================

commentList.addEventListener("submit", async e => {
    const form = e.target;

    if (!form.matches(".edit-comment-form, .edit-response-form")) {
        return;
    }

    e.preventDefault();

    const isComment = form.classList.contains("edit-comment-form");
    const type = isComment ? "comment" : "response";

    const element = form.closest(isComment ? ".comment" : ".response");

    const id = isComment
        ? element.dataset.cid
        : element.dataset.rid;
    
    // Validate ID
    if (!id || id === "undefined") {
        console.error(`Missing ${type} ID:`, element);
        alert(`Cannot edit: missing ${type} ID.`);
        return;
    }

    // Verify ownership
    if (element.dataset.userId !== currentUserId) return;

    const input = form.querySelector("input");
    const newText = input.value.trim();

    if (!newText) return;

    const saveButton = form.querySelector('[type="submit"]');
    saveButton.disabled = true;

    try {
        await sendRequest(`/${type}/${id}`, "PUT", {
            [type]: newText
        });

        const textElement = element.querySelector(`.${type}-text`);

        textElement.textContent = newText;
        textElement.hidden = false;

        form.remove();

    } catch (error) {
        alert(`Unable to edit ${type}.`);
        console.error(error);

    } finally {
        saveButton.disabled = false;
    }
});


// ==========================================
// CANCEL EDITING
// ==========================================

commentList.addEventListener("click", e => {
    if (!e.target.matches(".cancel-edit")) return;

    const form = e.target.closest("form");
    const isComment = form.classList.contains("edit-comment-form");

    const element = form.closest(isComment ? ".comment" : ".response");
    const type = isComment ? "comment" : "response";

    element.querySelector(`.${type}-text`).hidden = false;

    form.remove();
});


// ==========================================
// CREATE COMMENT
// POST /comments
// ==========================================

commentForm.addEventListener("submit", async e => {
    e.preventDefault();

    const input = commentForm.querySelector('[name="comment"]');
    const text = input.value.trim();

    if (!text) return;

    try {
        const result = await sendRequest("/comments", "POST", {
            eid,
            comment: text
        });

        commentList.appendChild(
            createCommentElement(result.cid, text, currentUserId)
        );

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

commentList.addEventListener("submit", async e => {
    const form = e.target;

    if (!form.matches(".response-form")) return;

    e.preventDefault();

    const comment = form.closest(".comment");
    const cid = comment.dataset.cid;

    const input = form.querySelector('[name="response"]');
    const text = input.value.trim();

    if (!text) return;

    try {
        const result = await sendRequest("/responses", "POST", {
            eid,
            cid,
            response: text
        });

        const responses = comment.querySelector(".responses");

        responses.appendChild(
            createResponseElement(result.rid, text, currentUserId)
        );

        input.value = "";
        form.hidden = true;
        responses.hidden = false;

        // Create Show/Hide Responses button
        let toggleButton = comment.querySelector(".toggle-responses");

        if (!toggleButton) {
            toggleButton = createButton("", "toggle-responses");
            comment.insertBefore(toggleButton, responses);
        }

        toggleButton.hidden = false;
        toggleButton.textContent = "Hide Responses";

        comment.querySelector(".toggle-response-form").textContent = "Respond";

    } catch (error) {
        alert("Unable to post response.");
        console.error(error);
    }
});


// ==========================================
// DELETE COMMENTS AND RESPONSES
// ==========================================

commentList.addEventListener("click", async e => {
    const button = e.target.closest(".delete-btn");

    if (!button) return;

    const type = button.dataset.type;

    if (type === "comment") {
        const comment = button.closest(".comment");

        if (comment.dataset.userId !== currentUserId) return;

        if (!confirm("Delete this comment and its responses?")) return;

        try {
            await sendRequest(`/comment/${comment.dataset.cid}`, "DELETE");
            comment.remove();

        } catch (error) {
            alert("Unable to delete comment.");
            console.error(error);
        }

    } else if (type === "response") {
        const response = button.closest(".response");
        const comment = response.closest(".comment");

        if (response.dataset.userId !== currentUserId) return;

        if (!confirm("Delete this response?")) return;

        try {
            await sendRequest(`/response/${response.dataset.rid}`, "DELETE");

            response.remove();

            const remaining = comment.querySelectorAll(".responses .response").length;
            const toggleButton = comment.querySelector(".toggle-responses");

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

commentList.addEventListener("click", e => {
    const comment = e.target.closest(".comment");
    if (!comment) return;

    if (e.target.matches(".toggle-responses")) {
        const responses = comment.querySelector(".responses");
        responses.hidden = !responses.hidden;
        e.target.textContent = responses.hidden
        ? "Show Responses"
        : "Hide Responses";
    }

    if (e.target.matches(".toggle-response-form")) {
        const form = comment.querySelector(".response-form");
        form.hidden = !form.hidden;
        e.target.textContent = form.hidden
        ? "Respond"
        : "Cancel";
    }
});