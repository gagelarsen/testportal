/*
 * Shared helpers for page scripts that call /api/.
 *
 * tpApi.csrfHeaders() reads the CSRF cookie on every call, so logging in
 * again in another tab doesn't leave this page holding a stale token.
 *
 * tpApi.errorMessage(xhr, context) turns a failed response into a sentence
 * for the tester. Insert it as text (.text(), textContent, alert), never as
 * HTML: it can contain values the server echoed back from the request.
 */
(function (window) {
    'use strict';

    var LOGIN_PROMPT = 'You may be logged out. Log in again (another tab keeps this page as it is), then retry.';

    function getCookie(name) {
        var prefix = name + '=';
        var cookies = document.cookie ? document.cookie.split(';') : [];
        for (var i = 0; i < cookies.length; i++) {
            var cookie = cookies[i].trim();
            if (cookie.indexOf(prefix) === 0) {
                return decodeURIComponent(cookie.substring(prefix.length));
            }
        }
        return null;
    }

    function csrfHeaders() {
        return { 'X-CSRFToken': getCookie('csrftoken') };
    }

    function responseBody(xhr) {
        if (xhr.responseJSON && typeof xhr.responseJSON === 'object') {
            return xhr.responseJSON;
        }
        try {
            var parsed = JSON.parse(xhr.responseText);
            return (parsed && typeof parsed === 'object') ? parsed : null;
        } catch (e) {
            return null;
        }
    }

    // DRF validation errors look like {"field": ["message", ...], ...}.
    function fieldErrors(body) {
        return Object.keys(body).map(function (field) {
            var value = body[field];
            var text = Array.isArray(value) ? value.join(' ') : String(value);
            return field === 'non_field_errors' ? text : field + ': ' + text;
        }).join(' ');
    }

    function reason(xhr) {
        var body = responseBody(xhr);
        if (body) {
            if (typeof body.detail === 'string') {
                return body.detail;
            }
            if (typeof body.error === 'string') {
                return body.error;
            }
            var fields = fieldErrors(body);
            if (fields) {
                return fields;
            }
        }
        if (xhr.status) {
            return xhr.status + ' ' + (xhr.statusText || 'error');
        }
        return 'The server could not be reached.';
    }

    function errorMessage(xhr, context) {
        var parts = [];
        if (context) {
            parts.push(context);
        }
        parts.push(reason(xhr));
        if (xhr.status === 401 || xhr.status === 403) {
            parts.push(LOGIN_PROMPT);
        }
        return parts.join(' ');
    }

    function showAlert(xhr, context) {
        window.alert(errorMessage(xhr, context));
    }

    window.tpApi = {
        csrfHeaders: csrfHeaders,
        errorMessage: errorMessage,
        showAlert: showAlert,
    };
})(window);
