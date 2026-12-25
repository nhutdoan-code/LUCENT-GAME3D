# Chup model cay tren nen trong suot cho build_notebook.py. Duong dan /tmp la noi dung khi lam viec, doi lai neu chay tren may khac.
import bpy,struct,sys,math,numpy as np
from mathutils import Vector
def rd(p):
    d=open(p,'rb').read();v,nv,ns=struct.unpack('<iii',d[4:16]);assert v==2;o=16;sub=[]
    for _ in range(ns):
        l=struct.unpack('<i',d[o:o+4])[0];n=d[o+4:o+4+l].decode();o+=4+l;sub.append((n,struct.unpack('<i',d[o:o+4])[0]));o+=4
    g=lambda t,c,k:(np.frombuffer(d,t,c,o).reshape(-1,k))
    P=g('<f4',nv*3,3);o+=nv*12;N=g('<f4',nv*3,3);o+=nv*12;C=g('u1',nv*4,4)/255.;o+=nv*4;U=g('<f4',nv*2,2);o+=nv*8;I=[]
    for n,c in sub:I.append((n,g('<i4',c,3)));o+=c*4
    assert o==len(d);return P,N,C,U,I
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;M={}
T='/tmp/tex/'
def mat(n):
    if n in M:return M[n]
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;N=t.nodes;L=t.links;b=[x for x in N if x.type=='BSDF_PRINCIPLED'][0];out=[x for x in N if x.type=='OUTPUT_MATERIAL'][0]
    b.inputs['Roughness'].default_value=.75;b.inputs['Specular IOR Level'].default_value=.3;M[n]=m
    if n=='Plant': # PLANTMAT
        a=N.new('ShaderNodeAttribute');a.attribute_name='c';L.new(a.outputs[0],b.inputs['Base Color']);return m
    if n=='Glass':b.inputs['Base Color'].default_value=(.02,.025,.03,1);b.inputs['Roughness'].default_value=.08;return m
    a=N.new('ShaderNodeAttribute');a.attribute_name='c';f={'Floor':'BarkSpruce','Leather':'Stone','Paper':'WoodOld'}.get(n,n)
    def img(x,sp):
        i=N.new('ShaderNodeTexImage');i.image=bpy.data.images.load(T+'T_%s.png'%x);i.image.colorspace_settings.name=sp;return i
    c=img(f,'sRGB');x=N.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;L.new(a.outputs[0],x.inputs[6]);L.new(c.outputs[0],x.inputs[7]);k=N.new('ShaderNodeVectorMath');k.operation='SCALE';k.inputs[3].default_value=4.6;L.new(x.outputs[2],k.inputs[0]);L.new(k.outputs[0],b.inputs['Base Color'])
    nm=img(f+'_N','Non-Color');nn=N.new('ShaderNodeNormalMap');L.new(nm.outputs[0],nn.inputs[1]);L.new(nn.outputs[0],b.inputs['Normal'])
    if n in('Stone','Leather'):
        for i in(c,nm):
            i.projection='BOX';i.projection_blend=.3
            q=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=((1.6,)*3 if n=='Stone' else (14,)*3);L.new(q.outputs['Object'],mp.inputs[0]);L.new(mp.outputs[0],i.inputs[0])
        L.remove(nn.outputs[0].links[0]);bp=N.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.02;L.new(c.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
    if n=='Foliage':
        L.remove(nn.outputs[0].links[0]);tr=N.new('ShaderNodeBsdfTranslucent');L.new(k.outputs[0],tr.inputs[0]);mx=N.new('ShaderNodeMixShader');mx.inputs[0].default_value=.35;L.new(b.outputs[0],mx.inputs[1]);L.new(tr.outputs[0],mx.inputs[2])
        tp=N.new('ShaderNodeBsdfTransparent');al=N.new('ShaderNodeMath');al.operation='GREATER_THAN';al.inputs[1].default_value=.4;L.new(c.outputs[1],al.inputs[0]);m2=N.new('ShaderNodeMixShader');L.new(al.outputs[0],m2.inputs[0]);L.new(tp.outputs[0],m2.inputs[1]);L.new(mx.outputs[0],m2.inputs[2]);L.new(m2.outputs[0],out.inputs[0])
    return m
def mesh(n):
    P,N,C,U,I=rd('/tmp/env/%s.lmesh'%n);F=np.concatenate([i for _,i in I])[:,::-1];me=bpy.data.meshes.new(n);me.vertices.add(len(P));me.vertices.foreach_set('co',P[:,[0,2,1]].ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,3));me.polygons.foreach_set('material_index',np.repeat(np.arange(len(I)),[len(i) for _,i in I]))
    me.update(calc_edges=True);uv=me.uv_layers.new(name='u');uv.data.foreach_set('uv',U[F.ravel()].ravel());ca=me.color_attributes.new('c','FLOAT_COLOR','POINT');L=C.copy();L[:,:3]=L[:,:3]**2.2;L[:,3]=1;ca.data.foreach_set('color',L.astype('f4').ravel())
    for a,_ in I:me.materials.append(mat(a))
    me.normals_split_custom_set_from_vertices(N[:,[0,2,1]].tolist());return me
def put(me,x=0,z=0,s=1,yaw=0):
    o=bpy.data.objects.new('o',me);o.location=(x,z,0);o.scale=(s,)*3;o.rotation_euler=(0,0,-math.radians(yaw));S.collection.objects.link(o)

which=sys.argv[1]
def rdp(p):
    d=open(p,'rb').read();v,nv,ni=struct.unpack('<iii',d[4:16]);o=16
    P=np.frombuffer(d,'<f4',nv*3,o).reshape(-1,3);o+=nv*12;N=np.frombuffer(d,'<f4',nv*3,o).reshape(-1,3);o+=nv*12;C=np.frombuffer(d,'u1',nv*4,o).reshape(-1,4)/255.;o+=nv*4;return P,N,C,np.frombuffer(d,'<i4',ni,o).reshape(-1,3)
def pm(n):
    P,N,C,F=rdp('/tmp/parts/dandelion_%s.lmesh'%n);F=F[:,::-1];me=bpy.data.meshes.new(n);me.from_pydata(P[:,[0,2,1]].tolist(),[],F.tolist());ca=me.color_attributes.new('c','FLOAT_COLOR','POINT');L=C.copy();L[:,:3]=L[:,:3]**2.2;L[:,3]=1;ca.data.foreach_set('color',L.astype('f4').ravel());me.materials.append(mat('Plant'));[setattr(p,'use_smooth',True) for p in me.polygons];return me
from mathutils import Matrix,Quaternion
def add(me,M):
    o=bpy.data.objects.new('o',me);o.matrix_world=M;S.collection.objects.link(o)
if which=='dandelion':
    lv=[pm('leaf_%d'%i) for i in(1,2,3,4)];st=pm('stem');sd=pm('seed');rc=pm('receptacle');bd=pm('closed')
    import random;random.seed(3)
    for i in range(15):
        L=[.112,.134,.15,.166,.152,.16,.142,.15,.128,.134,.112,.118,.096,.084,.068][i]
        add(lv[i%4],Matrix.Rotation(-math.radians(i*137.5+random.uniform(-14,14)),4,'Z')@Matrix.Rotation(math.radians(10+i*3.2),4,'X')@Matrix.Rotation(math.radians(random.uniform(-12,12)),4,'Y')@Matrix.Scale(L,4))
    for lean,az,h,ball in((5,20,.24,1),(20,-75,.155,0)):
        B=Matrix.Rotation(-math.radians(az),4,'Z')@Matrix.Rotation(-math.radians(lean),4,'X')
        add(st,B@Matrix.Diagonal((1.1,1.1,h,1)));H=B@Matrix.Translation((0,0,h))
        if not ball:add(bd,H@Matrix.Scale(1.2,4));continue
        add(rc,H);low=math.cos(math.radians(142))
        for i in range(120):
            u=1-(i+.5)/120*(1-low);a=i*2.39996;r=math.sqrt(1-u*u);d=Vector((math.cos(a)*r,math.sin(a)*r,u)).normalized()
            add(sd,H@Matrix.Translation((d.x*.005,d.y*.005,.0022+d.z*.0038))@Vector((0,0,1)).rotation_difference(d).to_matrix().to_4x4())
    c,sz,dist=(0,0,.125),.36,2
else:
    put(mesh('env_%s_0'%which));c={'spruce':(0,0,6.5),'pine':(0,0,6.8),'birch':(0,0,5.4)}[which];sz={'spruce':14.6,'pine':15.4,'birch':12.6}[which];dist=60
l=bpy.data.lights.new('s','SUN');l.energy=5;l.color=(1,.94,.84);l.angle=.01;lo=bpy.data.objects.new('s',l);S.collection.objects.link(lo);lo.rotation_euler=Vector((.75,.35,.75)).to_track_quat('Z','Y').to_euler()
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.42,.56,.8,1);w.node_tree.nodes['Background'].inputs[1].default_value=1.1
cam=bpy.data.cameras.new('c');cam.sensor_fit='VERTICAL';cam.clip_end=500;co=bpy.data.objects.new('c',cam);co.location=(0,0,.95);S.collection.objects.link(co);S.camera=co
S.render.engine='CYCLES';S.cycles.samples=14;S.cycles.transparent_max_bounces=24;S.cycles.max_bounces=4;S.view_settings.view_transform='AgX';S.view_settings.exposure=.5

cam.type='ORTHO';cam.ortho_scale=sz;cam.sensor_fit='VERTICAL'
el=.22 if which=='dandelion' else 0.02
co.location=(c[0],c[1]-dist*math.cos(el),c[2]+dist*math.sin(el));co.rotation_euler=(Vector(c)-co.location).to_track_quat('-Z','Y').to_euler();cam.clip_end=500;cam.clip_start=.01
S.render.film_transparent=True;S.cycles.samples=40;S.render.resolution_x=1400;S.render.resolution_y=1800;lo.rotation_euler=Vector((-.6,-.8,.9)).to_track_quat('Z','Y').to_euler()
S.render.filepath='/tmp/det/tree_%s.png'%which;bpy.ops.render.render(write_still=True)
