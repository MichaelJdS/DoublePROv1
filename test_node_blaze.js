const { BlazeApi } = require("blaze-api");
const doubleApi = BlazeApi("double");

doubleApi.event.on("double", (data) => {
    console.log("NOVO GIRO DOUBLE:", data);
});

doubleApi.event.on("close", (err) => {
    console.log("CLOSED:", err);
});

console.log("Rodando BlazeApi...");
