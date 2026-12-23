// Server-side preview also works for HEIC on browsers that can't display it.
const picker = document.querySelector('input[type="file"]');
const photo = document.getElementById("selection");
const label = document.getElementById("selection-label");
const original = photo.getAttribute("src");
const originalLabel = label.textContent;
let selected;
picker.closest("label").classList.add("enhanced");

picker.addEventListener("change", () => {
  if (selected) URL.revokeObjectURL(selected);
  const file = picker.files[0];
  selected = file ? URL.createObjectURL(file) : null;
  photo.hidden = !(selected || original);
  if (!photo.hidden) photo.src = selected || original;
  label.textContent = file ? "Change selected photo" : originalLabel;
});

photo.addEventListener("error", () => {
  photo.hidden = true;
  label.textContent = "Photo selected · Preview after saving";
});

const button = picker.form.querySelector("button[type=submit]");
const submitLabel = button.textContent;
picker.form.addEventListener("submit", () => {
  button.disabled = true;
  button.textContent = "Saving…";
});

window.addEventListener("pageshow", () => {
  button.disabled = false;
  button.textContent = submitLabel;
});
