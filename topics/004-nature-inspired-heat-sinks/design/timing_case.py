import numpy as np, os, sys
n=int(sys.argv[1]); a=8e-3; d=a/n; U=float(sys.argv[2]); np_=int(sys.argv[3])
nx,ny,nz=6*n,n,n+n//4
def w(p,s,cls='dictionary',obj=None):
    os.makedirs(os.path.dirname(p) or '.',exist_ok=True)
    open(p,'w').write('FoamFile{version 2.0;format ascii;class %s;object %s;}\n'%(cls,obj or os.path.basename(p))+s)
w('system/controlDict','application chtMultiRegionSimpleFoam;startFrom latestTime;startTime 0;stopAt endTime;endTime 300;deltaT 1;writeControl timeStep;writeInterval 300;writeFormat binary;runTimeModifiable false;')
w('system/fvSchemes','ddtSchemes{default steadyState;}gradSchemes{default Gauss linear;}divSchemes{default none;}laplacianSchemes{default Gauss linear corrected;}interpolationSchemes{default linear;}snGradSchemes{default corrected;}')
w('system/fvSolution','PIMPLE{nOuterCorrectors 1;}')
w('system/decomposeParDict','numberOfSubdomains %d;method simple;simpleCoeffs{n (%d 1 1);delta 0.001;}'%(np_,np_))
for r in('air','metal'): w(f'system/{r}/decomposeParDict','numberOfSubdomains %d;method simple;simpleCoeffs{n (%d 1 1);delta 0.001;}'%(np_,np_))
X,Y,Z=nx*d,ny*d,nz*d
w('system/blockMeshDict',f'''convertToMeters 1;vertices ((0 0 0)({X} 0 0)({X} {Y} 0)(0 {Y} 0)(0 0 {Z})({X} 0 {Z})({X} {Y} {Z})(0 {Y} {Z}));
blocks (hex (0 1 2 3 4 5 6 7)({nx} {ny} {nz}) simpleGrading (1 1 1));edges ();
boundary (inlet{{type patch;faces ((0 4 7 3));}}outlet{{type patch;faces ((1 2 6 5));}}bottom{{type wall;faces ((0 3 2 1));}}top{{type wall;faces ((4 5 6 7));}}sides{{type symmetry;faces ((0 1 5 4)(3 7 6 2));}});''')
k,j,i=np.meshgrid(np.arange(nz),np.arange(ny),np.arange(nx),indexing='ij')
x=(i+.5)*d*2*np.pi/a;y=(j+.5)*d*2*np.pi/a;z=(k+.5-n//4)*d*2*np.pi/a
g=np.sin(x)*np.cos(y)+np.sin(y)*np.cos(z)+np.sin(z)*np.cos(x)
sol=((abs(g)<.45)|(k<n//4))&(i>=n)&(i<5*n)
sol=sol.ravel(); print('cells',sol.size,'solid frac core',(abs(g)<.45).mean())
def z_(ids,nm): return f'{nm}{{type cellZone;cellLabels List<label> {len(ids)}(\n'+'\n'.join(map(str,ids))+');}\n'
open('zones','w').write('FoamFile{version 2.0;format ascii;class regIOobject;location "constant/polyMesh";object cellZones;}\n2(\n'+z_(np.where(~sol)[0],'air')+z_(np.where(sol)[0],'metal')+')\n')
w('constant/regionProperties','regions (fluid (air) solid (metal));')
w('constant/g','dimensions [0 1 -2 0 0 0 0];value (0 0 0);','uniformDimensionedVectorField')
w('constant/air/thermophysicalProperties','thermoType{type heRhoThermo;mixture pureMixture;transport const;thermo hConst;equationOfState rhoConst;specie specie;energy sensibleEnthalpy;}mixture{specie{molWeight 28.9;}equationOfState{rho 1.10;}thermodynamics{Cp 1007;Hf 0;}transport{mu 1.95e-5;Pr 0.706;}}')
w('constant/metal/thermophysicalProperties','thermoType{type heSolidThermo;mixture pureMixture;transport constIso;thermo hConst;equationOfState rhoConst;specie specie;energy sensibleEnthalpy;}mixture{specie{molWeight 27;}equationOfState{rho 2700;}thermodynamics{Cp 900;Hf 0;}transport{kappa 150;}}')
for r in('air','metal'): w(f'constant/{r}/radiationProperties','radiation off;radiationModel none;')
w('constant/air/turbulenceProperties','simulationType laminar;'); 
w('system/air/fvSchemes','ddtSchemes{default steadyState;}gradSchemes{default Gauss linear;}divSchemes{default none;div(phi,U) bounded Gauss linearUpwind grad(U);div(phi,h) bounded Gauss linearUpwind grad(h);div(phi,K) bounded Gauss linear;div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;}laplacianSchemes{default Gauss linear corrected;}interpolationSchemes{default linear;}snGradSchemes{default corrected;}')
w('system/metal/fvSchemes','ddtSchemes{default steadyState;}gradSchemes{default Gauss linear;}divSchemes{default none;}laplacianSchemes{default Gauss linear corrected;}interpolationSchemes{default linear;}snGradSchemes{default corrected;}')
w('system/air/fvSolution','solvers{p_rgh{solver GAMG;smoother GaussSeidel;tolerance 1e-9;relTol 0.02;}"(U|h)"{solver PBiCGStab;preconditioner DILU;tolerance 1e-10;relTol 0.05;}}SIMPLE{momentumPredictor yes;nNonOrthogonalCorrectors 0;frozenFlow false;}relaxationFactors{fields{p_rgh 0.3;rho 1;}equations{U 0.7;h 0.95;}}')
w('system/metal/fvSolution','solvers{h{solver PCG;preconditioner DIC;tolerance 1e-10;relTol 0.01;}}SIMPLE{nNonOrthogonalCorrectors 0;}relaxationFactors{equations{h 1;}}')
cp='type compressible::turbulentTemperatureCoupledBaffleMixed;Tnbr T;kappaMethod %s;value uniform 313.15;'
qA=17.446*4/.01
def fld(r,f,cls,dim,ini,b): w(f'0/{r}/{f}',f'dimensions {dim};internalField uniform {ini};boundaryField{{'+''.join(f'"{k}"{{{v}}}' for k,v in b.items())+'}',cls)
sy='type symmetry;'; zg='type zeroGradient;'
fld('air','U','volVectorField','[0 1 -1 0 0 0 0]',f'({U} 0 0)',{'.*':'type noSlip;','inlet':f'type fixedValue;value uniform ({U} 0 0);','outlet':zg,'sides':sy})
for q in('p','p_rgh'): fld('air',q,'volScalarField','[1 -1 -2 0 0 0 0]',101325,{'.*':'type calculated;value uniform 101325;' if q=='p' else 'type fixedFluxPressure;value uniform 101325;','outlet':'type calculated;value uniform 101325;' if q=='p' else 'type fixedValue;value uniform 101325;','sides':sy})
fld('air','T','volScalarField','[0 0 0 1 0 0 0]',313.15,{'.*':zg,'inlet':'type fixedValue;value uniform 313.15;','sides':sy,'air_to_metal':cp%'fluidThermo'})
fld('metal','T','volScalarField','[0 0 0 1 0 0 0]',330,{'.*':zg,'bottom':f'type fixedGradient;gradient uniform {qA/150};','sides':sy,'metal_to_air':cp%'solidThermo'})
fld('metal','p','volScalarField','[1 -1 -2 0 0 0 0]',101325,{'.*':'type calculated;value uniform 101325;','sides':sy})
