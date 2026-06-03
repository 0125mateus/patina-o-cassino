function validateIndexForm() {
  const nome = document.getElementById("idxNome")?.value.trim();
  if (!nome) {
    alert("Preencha o nome completo.");
    return false;
  }
  const tel = document.getElementById("idxTel")?.value.trim() || "";
  const digits = tel.replace(/\D/g, "");
  if (digits.length < 10) {
    alert("Preencha um telefone válido.");
    return false;
  }
  const apto = document.getElementById("idxApto")?.value.trim();
  if (!apto) {
    alert("Preencha o apartamento.");
    return false;
  }
  const entrada = document.getElementById("idxEntrada")?.value;
  const saida = document.getElementById("idxSaida")?.value;
  if (!entrada || !saida) {
    alert("Preencha entrada e saída da hospedagem.");
    return false;
  }
  if (entrada > saida) {
    alert("A data de entrada deve ser anterior ou igual à saída.");
    return false;
  }
  return true;
}

document.getElementById("btnEntrar")?.addEventListener("click", () => {
  if (!validateIndexForm()) return;
  sessionStorage.setItem("hospedeNome", document.getElementById("idxNome").value.trim());
  sessionStorage.setItem("hospedeTel", document.getElementById("idxTel").value.trim());
  sessionStorage.setItem("hospedeApto", document.getElementById("idxApto").value.trim());
  sessionStorage.setItem("resEntrada", document.getElementById("idxEntrada").value);
  sessionStorage.setItem("resSaida", document.getElementById("idxSaida").value);
  window.location.href = "/agendar/";
});
