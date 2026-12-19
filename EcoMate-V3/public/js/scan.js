//Grabs the three elements and checks what the user typed
const barcodeInput = document.getElementById("barcode");
const lookupButton = document.getElementById("lookup");
const scanMessage = document.getElementById("scan-message");

async function lookupBarcode() {
    const barcode = barcodeInput.value.trim();
    scanMessage.textContent = "";

    if (!/^\d{8,14}$/.test(barcode)) {
        scanMessage.textContent = "Enter the 8 to 14 digit printed under the barcode";
       return;
    }

    //Sends a request and pauses until reply arrives. Shows error if response is not okay
    scanMessage.textContent = "Looking up product";
    try {
        const response = await fetch("/products/" + barcode);
        const data = await response.json()

        if (!response.ok) {
            scanMessage.textContent = data.error || "Product lookup failed";
            return;
        }


        //Joins the brand and name, drops any that are empty, tells user to check result,
        //handles Flask not running or network failing
        const name = [data.brand, data.name].filter(Boolean).join(" ");
        document.getElementById("foodName").value = name;
        scanMessage.textContent = "Found " + (name || "unnamed product") + (data.size ? " (" + data.size + ")" : "") +
        ". Please check the details and add an expiry date";
        document.getElementById("expiryDate").focus();
    } catch (error) {
        scanMessage.textContent = "Could not reach server"
    }
}

//Connects to the button and enter key
lookupButton.addEventListener("click", lookupBarcode);
barcodeInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        event.preventDefault();
        lookupBarcode();
    }
});

const cameraButton=document.createElement('button');cameraButton.type='button';cameraButton.textContent='Scan with camera';lookupButton.after(cameraButton);
let stream=null;const video=document.createElement('video');video.playsInline=true;video.muted=true;video.style.maxWidth='100%';video.hidden=true;cameraButton.after(video);
function stopCamera(){if(stream)stream.getTracks().forEach(t=>t.stop());stream=null;video.srcObject=null;video.hidden=true;cameraButton.textContent='Scan with camera';}
window.addEventListener('pagehide',stopCamera);
cameraButton.onclick=async()=>{if(stream){stopCamera();return;}if(!window.BarcodeDetector||!navigator.mediaDevices?.getUserMedia){scanMessage.textContent='Camera scanning is unavailable in this browser. Enter the barcode manually.';return;}cameraButton.disabled=true;try{const detector=new BarcodeDetector();stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false});video.srcObject=stream;video.hidden=false;await video.play();cameraButton.textContent='Stop camera';cameraButton.disabled=false;const scan=async()=>{if(!stream)return;try{const codes=await detector.detect(video);const code=codes.find(c=>/^\d{8,14}$/.test(c.rawValue));if(code){barcodeInput.value=code.rawValue;stopCamera();await lookupBarcode();return;}if(stream)requestAnimationFrame(scan);}catch(e){stopCamera();scanMessage.textContent='Camera scan failed. Enter barcode manually.';}};scan();}catch(e){stopCamera();scanMessage.textContent='Camera unavailable or permission denied.';}finally{cameraButton.disabled=false;}};
