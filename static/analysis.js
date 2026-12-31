const btn = document.querySelectorAll(".tab_btn");
const tbl = document.querySelectorAll(".dataset_exp table");

btn.forEach(function(buton) {
    buton.addEventListener("click", function() {
        console.log(buton.dataset.tab);
        tbl.forEach(function(table) {
        table.hidden = true;
})

        const select = document.getElementById(buton.dataset.tab);
        select.hidden = false;

        btn.forEach(function(b) {
            b.classList.remove("active");
        });

        buton.classList.add("active");
    })
})
