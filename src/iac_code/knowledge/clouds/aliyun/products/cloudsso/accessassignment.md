# 云SSO 配置跨账号访问授权（AccessAssignment）

[云SSO（CloudSSO）](knowledge://clouds/aliyun/products/cloudsso/cloudsso.md) 的专题：`ALIYUN::CloudSSO::AccessAssignment`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-accessassignment)）为指定云SSO目录内的主体（云SSO用户或用户组）建立到目标账号的访问授权（访问分配），并引用一个访问配置（`AccessConfigurationId`）。

## 何时采用与资源区分

- 典型场景：目录、用户/用户组、访问配置与目标RD账号已存在（预先创建，或目录与主体由同模板 Directory/User/Group 创建，见[目录、用户与用户组管理](knowledge://clouds/aliyun/products/cloudsso/directory-user-group.md)），在此基础上声明一条访问分配。
- 本资源不创建目录、用户、用户组、访问配置或目标账号，也不管理组成员关系——把用户加入用户组见[把用户加入用户组](knowledge://clouds/aliyun/products/cloudsso/user-group-membership.md)；声明本资源不代表云端授权已生效。
- 与[UserProvision](knowledge://clouds/aliyun/products/cloudsso/userprovision.md)的区别：本资源建立访问授权，必填 `AccessConfigurationId`、无策略属性；后者配置RAM用户同步，必填 `DeletionStrategy`/`DuplicationStrategy`、无 `AccessConfigurationId`。两者不能互相替代，字段约束不得互相套用。

## 环境前提与关键约束

- 目录：`DirectoryId` 指向已存在的云SSO目录；由调用方提供ID，或经同模板Directory资源的 `{"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]}` 获取。
- 主体：`PrincipalType` 取值 `User`/`Group`；`PrincipalId` 必须与之配对——`User` 时为该目录内云SSO用户的ID；`Group` 分支的ID格式说明在文档摘录中未完整给出，未核实，需要时查官方schema，不得把UserProvision的 `g-********` 格式说明当作本资源已核实约束。不得把目录ID、访问配置ID或目标账号ID当作主体ID。
- 访问配置：`AccessConfigurationId` 由调用方提供；访问配置的创建资源类型未核实，需要时查官方schema。
- 目标：`TargetType` 当前仅允许 `RD-Account`（表示资源目录中的账号；当前官方schema的取值约束，版本差异以线上schema为准）；`TargetId` 为目标账号ID，由调用方提供，不是目录ID、主体ID或访问配置ID。目标账号的组织归属与授权前提未核实，依赖时查官方文档确认，不得假设已满足。
- 六个必填属性：`AccessConfigurationId`、`DirectoryId`、`PrincipalType`、`PrincipalId`、`TargetType`、`TargetId`。其余属性与其他部署模式的条件必选项未核实，使用前查官方资源定义。

## 与 Directory / Group / User 的组合（占位符片段）

最短局部片段（占位符，非完整模板）。假设同模板已声明Directory与User资源（未在此展示），主体为用户：

```json
{
  "Resources": {
    "<AccessAssignmentLogicalId>": {
      "Type": "ALIYUN::CloudSSO::AccessAssignment",
      "Properties": {
        "AccessConfigurationId": {"Ref": "<AccessConfigurationIdParameter>"},
        "DirectoryId": {"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]},
        "PrincipalType": {"Ref": "<PrincipalTypeParameter>"},
        "PrincipalId": {"Fn::GetAtt": ["<UserLogicalId>", "UserId"]},
        "TargetType": {"Ref": "<TargetTypeParameter>"},
        "TargetId": {"Ref": "<TargetIdParameter>"}
      }
    }
  }
}
```

- `PrincipalId` 取自User的 `UserId` 时，`PrincipalType` 必须为 `User`；主体为用户组时改用 `{"Fn::GetAtt": ["<GroupLogicalId>", "GroupId"]}` 并把 `PrincipalType` 置为 `Group`（`Group` 分支ID格式未核实，必需时先查官方schema）。
- 属性引用使ROS自动建立创建顺序依赖；Directory/Group/User挂 `Condition` 时，本资源及引用它的输出必须挂同一（或等价成立）条件；条件不成立的分支若仍需授权，相应ID只能由调用方提供的既有资源ID参数经 `Ref` 传入。条件不放宽六个必填属性与枚举约束，`PrincipalId` 仍须与 `PrincipalType` 匹配。
- 目录、主体、访问配置与目标账号均已存在且ID由调用方提供时，六个属性全部经 `Ref` 接对应String参数，不引入未要求的资源；可选属性未声明时由服务决定，需要确定行为时显式声明。

## 输出与未核实细节

- 未核实任何 `Fn::GetAtt` 输出属性，不要臆造属性名。
- 输出用 `{"Ref": "<AccessAssignmentLogicalId>"}` 引用已声明资源本身合法，用户指定这种输出时按其指定写入，不要以「优先 `Fn::GetAtt`」为由改写；`Ref` 返回值语义未核实，不宣称具体返回内容。需要资源属性输出时先查官方schema。
- 未核实项（`Group` 分支的 `PrincipalId` 格式、`Fn::GetAtt` 输出属性与 `Ref` 返回值语义、其余属性与条件必选项、访问配置创建资源、目标账号组织前提）：使用前查官方schema（ROS `GetResourceType` 元数据或上方资源定义页）；不得凭记忆写入或臆造字段、取值与层级。
- 模板层面能确定的是配置是否完整合法：六个必填属性齐全、`PrincipalType`/`TargetType` 枚举取值在允许范围内、`PrincipalId` 与 `PrincipalType` 配对、`Ref`/`Fn::GetAtt` 目标合法、`Condition` 名与 `Conditions` 定义一致；这些都不代表云端授权已生效。
- 云端授权是否生效、目标账号的登录与权限结果不在模板校验范围内；本页不提供未核实的控制台或API检查步骤。

字段与约束的查询入口见[主入口](knowledge://clouds/aliyun/products/cloudsso/cloudsso.md)。
