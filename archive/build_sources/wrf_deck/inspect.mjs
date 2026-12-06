import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/hp/Downloads/RF_Embedding_Similarities.pptx'));
await fs.writeFile('source-inspect.txt',(await p.inspect({kind:'slide,textbox,shape,layout',maxChars:30000})).ndjson);
for(let i=0;i<p.slides.items.length;i++){
 const b=await p.slides.items[i].export({format:'png',scale:1});
 await fs.writeFile(`reference-${i+1}.png`,new Uint8Array(await b.arrayBuffer()));
}
console.log('Rendered',p.slides.items.length);
