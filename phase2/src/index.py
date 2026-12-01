from collections import defaultdict
import sqlite3
import klayout.db as k
PITCH=4000
def tiles(b):
    for x in range(b.left//PITCH,b.right//PITCH+1):
        for y in range(b.bottom//PITCH,b.top//PITCH+1):
            yield x,y
def tile_box(t):
    x,y=t
    return k.Box(x*PITCH,y*PITCH,(x+1)*PITCH,(y+1)*PITCH)
class Index:
    def __init__(self,backend):
        self.boxes={}
        self.grid=defaultdict(set)
        self.db=None
        if backend=='rtree':
            self.db=sqlite3.connect(':memory:')
            self.db.execute('CREATE VIRTUAL TABLE idx USING rtree_i32(id,x0,x1,y0,y1)')
            self.ids={}
            self.keys={}
            self.serial=0
    def add(self,key,box):
        self.boxes[key]=box
        if self.db is None:
            for t in tiles(box): self.grid[t].add(key)
        else:
            self.serial+=1
            n=self.serial
            self.ids[key]=n
            self.keys[n]=key
            self.db.execute('insert into idx values(?,?,?,?,?)',(n,box.left,box.right,box.bottom,box.top))
    def remove(self,key):
        b=self.boxes.pop(key)
        if self.db is None:
            for t in tiles(b):
                bucket=self.grid[t];bucket.remove(key)
                if not bucket: del self.grid[t]
        else:
            n=self.ids.pop(key);del self.keys[n];self.db.execute('delete from idx where id=?',(n,))
    def query(self,b):
        if self.db is not None:
            return {self.keys[n] for n, in self.db.execute('select id from idx where x0<=? and x1>=? and y0<=? and y1>=?',(b.right,b.left,b.top,b.bottom))}
        candidates=set()
        for t in tiles(b): candidates.update(self.grid.get(t,()))
        return {i for i in candidates if self.boxes[i].touches(b)}
    def commit(self):
        if self.db is not None: self.db.commit()
