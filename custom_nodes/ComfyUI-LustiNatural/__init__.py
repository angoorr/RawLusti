"""Small, CPU-only delivery helper for LustiKrea Natural."""
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
import json
import uuid
import numpy as np
from PIL import Image, ImageCms, ImageOps, PngImagePlugin
import folder_paths

INSTAGRAM = {"3:4 feed": (1080,1440), "4:5 feed": (1080,1350), "1:1 feed": (1080,1080), "9:16 story": (1080,1920)}
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
LIMIT = 4_900_000

def fit(im, size):
    # A single aspect-preserving center crop / Lanczos resize; no model or filters.
    return ImageOps.fit(im, size, method=Image.Resampling.LANCZOS, centering=(0.5,0.5))

def jpeg(im, cap=None):
    # Encode from the original RGB pixels each time, never a prior JPEG.
    for quality in (95,92,90,87,85,80,75):
        buf = BytesIO()
        im.save(buf, format='JPEG', quality=quality, subsampling=0, optimize=False, icc_profile=SRGB)
        data = buf.getvalue()
        if cap is None or len(data) <= cap:
            return data, quality
    # Rare high-entropy or exceptionally large image: preserve ratio and retry.
    while max(im.size) > 256:
        im = im.resize(tuple(max(1,round(v*0.85)) for v in im.size), Image.Resampling.LANCZOS)
        buf = BytesIO()
        im.save(buf, format='JPEG', quality=85, subsampling=0, optimize=False, icc_profile=SRGB)
        if len(buf.getvalue()) <= cap:
            return buf.getvalue(), 85
    raise ValueError('Unable to meet the X delivery size limit.')

def atomic_write(path, data):
    temp = path.with_name(path.name + '.tmp')
    try:
        temp.write_bytes(data)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)

class LKSocialExport:
    @classmethod
    def INPUT_TYPES(cls):
        return {'required': {'image': ('IMAGE',),
            'save_master': ('BOOLEAN', {'default': True, 'label_on':'save', 'label_off':'off'}),
            'instagram': (['Off', *INSTAGRAM], {'default':'3:4 feed'}),
            'pinterest': ('BOOLEAN', {'default': True, 'label_on':'save', 'label_off':'off'}),
            'x_reddit': ('BOOLEAN', {'default': True, 'label_on':'save', 'label_off':'off'}),
            'master_workflow_metadata': ('BOOLEAN', {'default': True})},
            'hidden': {'prompt':'PROMPT', 'extra_pnginfo':'EXTRA_PNGINFO'}}
    RETURN_TYPES = ()
    FUNCTION = 'save'
    OUTPUT_NODE = True
    CATEGORY = 'LustiKrea/Delivery'
    DESCRIPTION = 'Select only the files you want. Instagram/Pinterest center crop; X/Reddit preserves framing. Social JPEGs omit prompt/workflow metadata; disclose AI origin when posting.'
    def save(self, image, save_master, instagram, pinterest, x_reddit, master_workflow_metadata, prompt=None, extra_pnginfo=None):
        if not (save_master or instagram != 'Off' or pinterest or x_reddit):
            return {'ui': {'images': []}}
        if instagram != 'Off' and instagram not in INSTAGRAM:
            raise ValueError('Unknown Instagram preset')
        if image.ndim != 4 or image.shape[-1] != 3:
            raise ValueError('Expected an RGB IMAGE batch [B,H,W,3]')
        subfolder = 'LustiKrea/' + datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:10]
        root = Path(folder_paths.get_output_directory()) / subfolder
        root.mkdir(parents=True, exist_ok=False)
        results = []
        manifest = []
        for index, tensor in enumerate(image, 1):
            arr = tensor.detach().float().cpu().numpy()
            arr = np.rint(np.clip(np.nan_to_num(arr, nan=0.0, posinf=1.0, neginf=0.0),0,1)*255).astype(np.uint8)
            im = Image.fromarray(arr, 'RGB')
            def emit(label, data, ext, quality=None):
                name = f'{index:03d}_{label}.{ext}'
                atomic_write(root/name, data)
                with Image.open(BytesIO(data)) as check:
                    size = list(check.size)
                results.append({'filename':name,'subfolder':subfolder,'type':'output'})
                manifest.append({'file':name,'size':size,'bytes':len(data),'jpeg_quality':quality})
            if save_master:
                info = PngImagePlugin.PngInfo()
                if master_workflow_metadata:
                    if prompt is not None: info.add_text('prompt',json.dumps(prompt))
                    for key, value in (extra_pnginfo or {}).items():
                        if key != 'prompt': info.add_text(str(key),json.dumps(value))
                buf = BytesIO()
                im.save(buf,format='PNG',pnginfo=info,icc_profile=SRGB,compress_level=4)
                emit('master',buf.getvalue(),'png')
            if instagram != 'Off':
                data,q = jpeg(fit(im,INSTAGRAM[instagram]))
                emit('instagram_'+instagram.replace(':','x').replace(' ','_'),data,'jpg',q)
            if pinterest:
                data,q = jpeg(fit(im,(1000,1500)))
                emit('pinterest',data,'jpg',q)
            if x_reddit:
                data,q = jpeg(im,LIMIT)
                emit('x_reddit',data,'jpg',q)
        atomic_write(root/'manifest.json',json.dumps({'files':manifest,'ai_generated':True,'crop':'Instagram and Pinterest center crop; X/Reddit retains aspect ratio'},indent=2).encode('utf-8'))
        return {'ui': {'images':results}}

NODE_CLASS_MAPPINGS = {'LKSocialExport': LKSocialExport}
NODE_DISPLAY_NAME_MAPPINGS = {'LKSocialExport':'Social Export | LustiKrea'}

# Fixed dimensions and an explicit custom mode. No interpolation or image processing.
RESOLUTION_PRESETS = {
    'iPhone Standard (3:4) · 1152 × 1536': (1152,1536),
    'iPhone High Quality (3:4) · 1536 × 2048': (1536,2048),
    'Instagram (4:5) · 1280 × 1600': (1280,1600),
    'Pinterest (2:3) · 1024 × 1536': (1024,1536),
    'Story (9:16) · 1152 × 2048': (1152,2048),
    'Square (1:1) · 1152 × 1152': (1152,1152),
}
CUSTOM = 'Custom Resolution'

class LKResolutionPreset:
    @classmethod
    def INPUT_TYPES(cls):
        return {'required': {
            'preset': ([*RESOLUTION_PRESETS,CUSTOM], {'default':next(iter(RESOLUTION_PRESETS))}),
            'custom_width': ('INT', {'default':1152,'min':256,'max':2048,'step':16,'tooltip':'Used only when Custom Resolution is selected.'}),
            'custom_height': ('INT', {'default':1536,'min':256,'max':2048,'step':16,'tooltip':'Used only when Custom Resolution is selected.'}),
            'batch_size': ('INT', {'default':1,'min':1,'max':4,'step':1,'tooltip':'Use 1 when running either correction.'})}}
    RETURN_TYPES = ('LATENT',)
    FUNCTION = 'generate'
    CATEGORY = 'LustiKrea/Generation'
    DESCRIPTION = 'Choose a named native generation size or Custom Resolution. Custom width and height are ignored for named presets. No upscaling. Krea2 16-channel latent.'

    @staticmethod
    def dimensions(preset, custom_width, custom_height, batch_size):
        if preset == CUSTOM:
            width,height = custom_width,custom_height
        elif preset in RESOLUTION_PRESETS:
            width,height = RESOLUTION_PRESETS[preset]
        else:
            raise ValueError('Unknown resolution preset')
        if any(not isinstance(v,int) or isinstance(v,bool) or not 256<=v<=2048 or v%16 for v in (width,height)):
            raise ValueError('Custom width and height must be multiples of 16 between 256 and 2048.')
        if not isinstance(batch_size,int) or isinstance(batch_size,bool) or not 1<=batch_size<=4:
            raise ValueError('Batch size must be 1–4. Use 1 with corrections.')
        return width,height

    def generate(self,preset,custom_width,custom_height,batch_size):
        import torch
        import comfy.model_management as mm
        width,height=self.dimensions(preset,custom_width,custom_height,batch_size)
        dtype=mm.intermediate_dtype() if hasattr(mm,'intermediate_dtype') else torch.float32
        latent=torch.zeros((batch_size,16,height//8,width//8),device=mm.intermediate_device(),dtype=dtype)
        return ({'samples':latent,'downscale_ratio_spacial':8},)

class LKPromptFallback:
    @classmethod
    def INPUT_TYPES(cls):
        return {'required':{'original':('STRING',{'forceInput':True}),'rewritten':('STRING',{'forceInput':True})}}
    RETURN_TYPES=('STRING',)
    FUNCTION='select'
    CATEGORY='LustiKrea/Prompt'
    DESCRIPTION='Return original text if the optional rewrite is blank. Does not guarantee identity or trigger retention in a nonempty rewrite.'
    def select(self,original,rewritten):
        return (rewritten.strip() if rewritten and rewritten.strip() else original,)

NODE_CLASS_MAPPINGS.update({'LKResolutionPreset':LKResolutionPreset,'LKPromptFallback':LKPromptFallback})
NODE_DISPLAY_NAME_MAPPINGS.update({'LKResolutionPreset':'Resolution Preset | LustiKrea','LKPromptFallback':'Prompt Fallback | LustiKrea'})
