if(!Array.prototype.flatMap)Array.prototype.flatMap=function(f){return [].concat.apply([],this.map(f))};
if(!Array.prototype.includes)Array.prototype.includes=function(x){return this.indexOf(x)!==-1};
if(!Object.values)Object.values=function(o){return Object.keys(o).map(function(k){return o[k]})};
if(!Object.entries)Object.entries=function(o){return Object.keys(o).map(function(k){return [k,o[k]]})};
