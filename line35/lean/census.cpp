#include <algorithm>
#include <cassert>
#include <iostream>
#include <fstream>
#include <string>
#include <cstring>
#include <vector>
#include <cstdint>
using namespace std;
struct Cell{uint64_t output;int code,peak;};
Cell lut[4096][8];
void init(){
    for(int q=0;q<4096;q++)for(int x=0;x<=7;x++){
        int r=x==1,d=x?x-1:0,peak=-100;
        uint64_t out=0;
        for(int j=5;j>=0;j--){
            int a=(q>>(2*j))&3;
            int s=(a==1&&!d);
            out=out*256+(s==r?'1':r?'2':'3');
            d=max(0,d+(a==2)-(a==1));
            peak=max(peak,d);r=s;
        }
        lut[q][x]={out,d?d+1:r,peak};
    }
}
int main(int argc,char**argv){
    // Little endian, six ASCII digits per table lookup. Word followed by virtual ones.
    assert(argc==4);
    init();
    int from=stoi(argv[1]),to=stoi(argv[2]);
    string word="2",temp,H[]={"2","1","3","1323","1313","1331"};
    if(from>1){ifstream in("word"+to_string(from)+".txt");assert(in>>word);}
    long long six=0,all=0;
    int peak=0,episodes=0;
    int seen[89][2]={};
    bool lock[89]={};
    for(int r:{3,4,21,22,37,39,42,50,55,58,59,79,80})lock[r]=true;
    ofstream history("history"+to_string(from)+".tsv");
    for(int t=from;t<=to;t++){
        int n=word.size(),x=1,j=n;
        temp.resize(n+12);
        word.resize(n+2);
        int hi=0;
        while(j>=39){
            j-=6;
            uint64_t u;memcpy(&u,&word[j],8);
            u&=0x030303030303ULL;
            u=(u|(u>>6))&0x000F000F000FULL;
            int a=(u&15)|((u>>12)&240)|((u>>24)&3840);
            int extra=max(0,x-7);
            auto v=lut[a][x-extra];
            x=extra?max(1,v.code)+extra:v.code;
            hi=max(hi,v.peak+extra);
            memcpy(&temp[j+5],&v.output,6);
        }
        while(j){
            j--;
            if(j==32&&t>=205){
                int d=max(0,x-1);
                if(d>1|| (lock[t%89]&&d)){
                    cout<<"BREACH "<<t<<" "<<d<<endl;
                    ofstream("breach.txt")<<word.substr(0,n)<<endl;return 3;
                }
                seen[t%89][d]++;
                history<<t<<" "<<n<<" "<<word.substr(0,33)<<" "<<d<<"\n";
            }
            int a=word[j]-'0',d=max(0,x-1),s=a==1&&!d;
            temp[j+5]=s==(x==1)?'1':s?'3':'2';
            d=max(0,d+(a==2)-(a==1));x=d?d+1:s;
            hi=max(hi,d);
        }
        all+=n;peak=max(peak,hi);
        int g=max(0,x-1);
        assert(g<6&&temp[n+4]=='2');
        if(t==230773){string a;ifstream in("../seven.txt");assert(in>>a);assert(a==word.substr(0,n));}
        if(t==15||t==30354||t==to||t==365537)cout<<"epoch "<<t<<" "<<n<<" "<<word.substr(0,29)<<" "<<g<<endl;
        if(t==30354){string a;ifstream in("../row30354.txt");assert(in>>a);assert(a==word.substr(0,n));}
        int h=H[g].size();
        temp[4]=(g<2)==(x==1)?'1':x==1?'2':'3';
        copy(H[g].begin(),H[g].end(),temp.begin()+4-h);
        temp.erase(0,4-h);temp.resize(n+1+h);
        word.swap(temp);
    }
    cout<<"stats "<<from<<" "<<to<<" "<<all<<" peak "<<peak<<endl;
    if(!history.good())return 2;
    {ofstream out("word"+to_string(to+1)+".txt");out<<word<<endl;assert(out.good());}
}
