import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/hp/Downloads/RF_Embedding_Similarities.pptx'));
console.log(p.help('*',{search:'image.delete|slide.images|presentation.layouts|master',include:['index','notes','examples'],maxChars:10000}).ndjson);
console.log((await p.inspect({kind:'image,layout',maxChars:12000})).ndjson);
