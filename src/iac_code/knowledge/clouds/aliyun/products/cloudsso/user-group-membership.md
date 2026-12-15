# 云SSO 把用户加入用户组

[云SSO（CloudSSO）](knowledge://clouds/aliyun/products/cloudsso/cloudsso.md) 的专题：目录、用户与用户组均已存在（预先创建，或由同模板 `ALIYUN::CloudSSO::Directory`/`User`/`Group` 声明），需要建立「用户属于组」的成员关系时，使用 `ALIYUN::CloudSSO::UserToGroupAddition`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-usertogroupaddition)）。

## 何时采用

- 仅声明 `Group` 与 `User` 不会建立成员关系；成员关系必须由本资源显式声明。
- 一条资源只表达「一个用户 + 一个用户组」：三个属性都是单值string，多用户或多组归属需按组合分别声明多条资源。
- 与另外两类「关系」操作区分：`AccessAssignment` 建立到目标账号的访问授权（见[配置跨账号访问授权](knowledge://clouds/aliyun/products/cloudsso/accessassignment.md)）；`UserProvision` 配置RAM用户同步（见[把身份同步为RAM用户](knowledge://clouds/aliyun/products/cloudsso/userprovision.md)）。加入用户组不等于获得账号访问权限，三者字段约束不得互相套用。
- 以用户组为主体做访问分配或用户预置时，组的成员构成由本资源管理：增减成员只改成员关系，不动授权或预置配置。

## 必填输入与依赖

- 三个必填string属性：`DirectoryId`（目录ID）、`GroupId`（用户组ID）、`UserId`（用户ID）。三者须与既有定义一致：用户与用户组属于 `DirectoryId` 指向的同一目录，不得跨目录或跨环境混用。各ID的格式与长度约束未在文档中给出，需要时查官方资源定义，不要把 `UserProvision` 的 `g-********` 格式说明套用到本资源。
- 本资源不创建目录、用户或用户组，只声明一条成员关系。
- 三个属性官方均标注不允许更新（允许更新：否）：换目录、换组或换用户是另一条成员关系，成员变动用新增/删除本资源表达，不要计划原地修改这三个ID。
- 标识来源两种：既有对象由调用方提供ID，经String参数 `Ref` 传入；同模板创建时经 `Fn::GetAtt` 引用——`DirectoryId` ← Directory的 `DirectoryId`、`GroupId` ← Group的 `GroupId`、`UserId` ← User的 `UserId`（三个输出属性见[目录、用户与用户组管理](knowledge://clouds/aliyun/products/cloudsso/directory-user-group.md)）。属性引用使ROS自动建立创建顺序依赖。
- 条件依赖链：被引用资源挂 `Condition` 时，本资源须挂同一（或等价成立）条件；条件不成立的分支不得引用未创建资源的属性，只能改用调用方提供的既有ID参数经 `Ref` 传入。条件不放宽三个必填属性。按环境/模式分支管理成员关系时，为每个分支各声明一条本资源，分别引用该分支的标识并挂互斥条件。
- 输出：官方资源定义的返回值为「无」，本资源不提供任何 `Fn::GetAtt` 输出属性，不要对其使用 `Fn::GetAtt` 或臆造属性名；`Ref` 引用已声明资源本身合法，用户指定以 `Ref` 输出时按其指定写入；官方未说明 `Ref` 的返回值内容，不宣称具体返回内容。需要在Outputs暴露目录/组/用户标识时，输出对应的输入参数或上游资源的已核实输出。
- 其余属性与其他部署模式的条件必选项以官方资源定义为准。

## 最小变更：在既有模板上只新增成员关系

适用：模板已定义目录、用户与用户组（资源或参数），仅缺成员关系。

- 只新增一条 `UserToGroupAddition` 资源，三个属性经 `Ref`/`Fn::GetAtt` 复用既有标识（同一参数名或同一 `Fn::GetAtt` 目标）；既有资源、参数、条件与输出的取值保持原样，不新增未要求的参数、输出或元数据。
- 复用既有标识时只引用、不改值：不要为「配套」而改动既有资源属性、参数取值或已有输出，也不要趁机改名或补齐未要求的可选属性。
- 改动后不再被引用的参数与条件可以原样保留：例如把某个属性的 `Ref` 指向另一个已声明参数后，原参数与未被使用的条件定义仍留在模板中。清理它们属于另一次变更，不要与补成员关系混在一起。
- 只调整某属性的引用目标时同理：只改该处引用，其余定义与取值保留。
- 最短局部片段（占位符，非完整模板；假设同模板已声明 Directory/User/Group 资源）：

```json
{
  "Resources": {
    "<MembershipLogicalId>": {
      "Type": "ALIYUN::CloudSSO::UserToGroupAddition",
      "Properties": {
        "DirectoryId": {"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]},
        "GroupId": {"Fn::GetAtt": ["<GroupLogicalId>", "GroupId"]},
        "UserId": {"Fn::GetAtt": ["<UserLogicalId>", "UserId"]}
      }
    }
  }
}
```

- 三个标识由调用方参数提供时，把对应属性改为 `{"Ref": "<对应参数名>"}`，其余结构不变；分支创建时给本资源挂与该分支资源相同的 `Condition`。

## 易错边界

- 不要为「建立关系」改写既有 `Group`/`User` 的属性；这两类资源没有成员属性，成员关系只能由本资源表达。
- `DirectoryId`、`GroupId`、`UserId` 不得互相错填（如把用户ID填入 `GroupId`，或把目标账号ID当作目录ID）。
- 把其他环境/分支的标识接到本分支的成员关系上会造成跨环境接线错误；每个分支只引用自己分支的标识。
- 声明本资源仅表示模板中定义了成员关系；同一用户与用户组重复加入、移除或更新成员关系的云端行为均未核实，需要时查官方文档，不要据此推断幂等或级联删除行为。

字段与约束的查询入口见[主入口](knowledge://clouds/aliyun/products/cloudsso/cloudsso.md)。
