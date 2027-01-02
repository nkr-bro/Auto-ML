async function updateStatus() {
    const r = await fetch("/status")

    const d = await r.json()


    document.getElementById("cpu_value").textContent = d.cpu + "%";
    document.getElementById("ram_value").textContent = d.ram + "%";
    document.getElementById("cpu_bar").style.width = d.cpu + "%";
    document.getElementById("ram_bar").style.width = d.ram + "%";
    document.getElementById("server_state").textContent = "Online";
    document.getElementById("server_state").style.color = "lightgreen";
}

updateStatus();
setInterval(updateStatus, 3000);