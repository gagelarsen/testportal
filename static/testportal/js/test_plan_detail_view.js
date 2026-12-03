$(document).ready(function() {
    
    // Test Case Context Menu
    $(function() {
        $.contextMenu({
            selector: '.test-plan-test-case-row', 
            callback: function(key, options) {
                var case_id = $(this).data('test-case-id');
                if (key == 'delete-test-case') {
                    var case_name = $(this).data('test-case-name');
                    var table_row = $(this);
                    if (confirm(`Are you sure you want to delete this test case? (${case_name})`) == true) {
                        $.ajax({
                            url: `/api/delete/test-cases/${case_id}`,
                            type: "POST",
                            headers: tpApi.csrfHeaders(),
                            cache: false,
                            contentType: false,
                            processData: false,
                            success: function (response) {
                                alert(`Successfully deleted test case - ${case_name}`);
                                table_row.remove();
                            },
                            error: function(error){
                                tpApi.showAlert(error, 'Unable to delete the test case.');
                            }
                        });
                    }
                } else if (key == 'view-test-case') {
                    window.location = `/test-cases/${case_id}`;
                } else if (key == 'edit-test-case') {
                    window.location = `/test-cases/${case_id}/update`;
                }
            },
            items: {
                "delete-test-case": {name: "Delete Test Case", icon: "fa-thin fa-trash"},
                "view-test-case": {name: "View Test Case", icon: "fa-thin fa-eye"},
                "edit-test-case": {name: "Edit Test Case", icon: "fa-thin fa-pen-to-square"},
            }
        });
    });
});