import {test} from 'node:test';
import assert from 'node:assert/strict';
import {requestGuard} from '../src/lib/requestGuard.ts';

test('optional gate and durable budget outcomes',async()=>{
 const request=new Request('http://localhost/api/analyse');
 assert.equal(await requestGuard(request),null);
 process.env.CLIP_PASSCODE='secret';
 assert.equal((await requestGuard(request)).status,401);
 const paired=new Request(request,{headers:{'x-clip-passcode':'secret'}});
 assert.equal(await requestGuard(paired),null);
 process.env.CLIP_REQUESTS_PER_MINUTE='5';
 assert.equal((await requestGuard(paired)).status,503);
 process.env.CLIP_REDIS_URL='https://store.invalid';
 process.env.CLIP_REDIS_TOKEN='test';
 const original=global.fetch;
 for(const [result,status] of [[0,null],[1,429],[2,429]]){
  global.fetch=async()=>Response.json({result});
  assert.equal((await requestGuard(paired))?.status??null,status);
 }
 global.fetch=original;
});
