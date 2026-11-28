function openProduct(){document.getElementById('productModal').hidden=false;document.getElementById('modalTitle').textContent='Add product';document.querySelector('.product-form').reset();document.getElementById('f-id').value='';toggleInventory();}
function closeProduct(){document.getElementById('productModal').hidden=true;}
function toggleInventory(){const el=document.getElementById('inventoryFields');if(el)el.hidden=!document.getElementById('f-track_inventory').checked;}
function editProduct(p){openProduct();document.getElementById('modalTitle').textContent='Edit product';for(const k of ['id','category','name','status','dose','unit','frequency','administrations_week','route','start_date','end_date','next_date','notes','stock_qty','stock_unit','pack_size','reorder_at']){const e=document.getElementById('f-'+k);if(e)e.value=p[k]??'';}document.getElementById('f-track_inventory').checked=!!p.track_inventory;toggleInventory();}
let calcMode='vial';
function setMode(mode){calcMode=mode;document.getElementById('vialInputs').hidden=mode!=='vial';document.getElementById('liquidInputs').hidden=mode!=='liquid';document.getElementById('modeVial').classList.toggle('active',mode==='vial');document.getElementById('modeLiquid').classList.toggle('active',mode==='liquid');document.getElementById('calcResult').querySelector('strong').textContent='—';document.getElementById('syringeResults').hidden=true;}
function calculate(){const target=Number(document.getElementById('targetAmount').value);const targetUnit=document.getElementById('targetUnit').value;let concentrationMgMl;
if(!(target>0)){showCalcError('Enter a positive target amount.');return;}
const targetMg=target*(targetUnit==='mcg'?0.001:1);
if(calcMode==='vial'){const amount=Number(document.getElementById('vialAmount').value);const unit=document.getElementById('vialUnit').value;const volume=Number(document.getElementById('finalVolume').value);if(!(amount>0&&volume>0)){showCalcError('Enter a positive vial amount and final volume.');return;}concentrationMgMl=(amount*(unit==='mcg'?0.001:1))/volume;}
else{const conc=Number(document.getElementById('concentration').value);const unit=document.getElementById('concentrationUnit').value;if(!(conc>0)){showCalcError('Enter a positive concentration.');return;}concentrationMgMl=conc*(unit==='mcg/ml'?0.001:1);}
const ml=targetMg/concentrationMgMl;if(!Number.isFinite(ml)||ml<=0){showCalcError('Check the entered values and units.');return;}
document.getElementById('calcResult').querySelector('strong').textContent=ml.toFixed(4)+' ml';document.getElementById('calcResult').querySelector('span').textContent='Calculated volume from the values entered.';document.getElementById('u100').textContent=(ml*100).toFixed(2);document.getElementById('u40').textContent=(ml*40).toFixed(2);document.getElementById('syringeResults').hidden=false;}
function showCalcError(msg){document.getElementById('calcResult').querySelector('strong').textContent='Check inputs';document.getElementById('calcResult').querySelector('span').textContent=msg;document.getElementById('syringeResults').hidden=true;}

document.addEventListener('keydown', function(event) {
    if (event.key === 'Escape') closeProduct();
});
document.addEventListener('click', function(event) {
    const modal = document.getElementById('productModal');
    if (modal && event.target === modal) closeProduct();
});


/* Show the original Slam' Stack logo when opened as an installed app. */
(function () {
    const standalone =
        window.matchMedia('(display-mode: standalone)').matches ||
        window.navigator.standalone === true;

    if (!standalone) return;

    try {
        if (sessionStorage.getItem('slamLaunchShown') === '1') return;
        sessionStorage.setItem('slamLaunchShown', '1');
    } catch (_) {}

    document.body.classList.add('pwa-launching');

    const screen = document.getElementById('launch-screen');
    if (!screen) return;

    window.setTimeout(function () {
        screen.classList.add('is-hiding');
        window.setTimeout(function () {
            document.body.classList.remove('pwa-launching');
            screen.remove();
        }, 700);
    }, 1400);
})();
