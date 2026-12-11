# 云SSO 把身份同步为RAM用户（UserProvision）

[云SSO（CloudSSO）](knowledge://clouds/aliyun/products/cloudsso/cloudsso.md) 的专题：`ALIYUN::CloudSSO::UserProvision`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-userprovision)）配置云SSO到目标RD账号的RAM用户同步（用户预置），把指定目录下的主体（云SSO用户或用户组）预置到目标账号。

## 何时采用与资源区分

- 典型场景：目录、用户/用户组已存在（预先创建，或由同模板 Directory/User/Group 创建，见[目录、用户与用户组管理](knowledge://clouds/aliyun/products/cloudsso/directory-user-group.md)），在此基础上为指定主体配置到目标RD账号的预置。
- 本资源不创建目录、用户、用户组或目标账号；声明本资源不代表云端同步已完成。
- 与[AccessAssignment](knowledge://clouds/aliyun/products/cloudsso/accessassignment.md)的区别：本资源配置RAM用户同步，必填 `DeletionStrategy`/`DuplicationStrategy`、无 `AccessConfigurationId`；后者建立访问授权，必填 `AccessConfigurationId`、无策略属性。两者不能互相替代，字段约束不得互相套用。用户组成员关系见[把用户加入用户组](knowledge://clouds/aliyun/products/cloudsso/user-group-membership.md)。

## 环境前提与关键约束

- 目录：`DirectoryId` 指向已存在的云SSO目录；由调用方提供ID，或经同模板Directory资源的 `{"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]}` 获取。
- 主体：`PrincipalType` 取值 `User`/`Group`；`PrincipalId` 必须与之配对——`Group` 时为用户组ID（`g-********` 形式），不得填用户ID；`User` 分支的ID格式说明在文档摘录中未完整给出，需要时查官方schema，不得凭记忆补写。不得把目录ID、目标账号ID当作主体ID。
- 目标：`TargetType` 当前仅允许 `RD-Account`（当前官方schema的取值约束，版本差异以线上schema为准，不作永久限制推广）；`TargetId` 为目标RD账号ID，由调用方提供，不是目录ID或主体ID。目标账号是否须属于同一资源目录组织、是否须预先开通云SSO相关授权未核实，依赖这些前提时查官方文档确认，不得假设已满足。
- 策略：`DeletionStrategy` 取值 `Delete`/`Keep`（移除同步时对已同步RAM用户的处理策略），`DuplicationStrategy` 取值 `KeepBoth`/`TakeOver`（RAM中已存在同名用户时的处理策略）。两组独立枚举，取值不得混用或互相替代；各取值的详细行为语义在文档摘录中未完整给出，按语义选择时查官方schema，不得臆造细节。
- 可选 `Description` 仅在场景需要时写入；其长度上限未核实，不得套用Group/User的1024字符上限。
- 七个必填属性：`DirectoryId`、`PrincipalType`、`PrincipalId`、`TargetType`、`TargetId`、`DeletionStrategy`、`DuplicationStrategy`。其余属性与其他部署模式的条件必选项未核实，使用前查官方资源定义。

## 与 Directory / Group / User 的组合（占位符片段）

最短局部片段（占位符，非完整模板）。假设同模板已声明Directory与Group资源（未在此展示），主体为用户组：

```json
{
  "Resources": {
    "<UserProvisionLogicalId>": {
      "Type": "ALIYUN::CloudSSO::UserProvision",
      "Properties": {
        "DirectoryId": {"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]},
        "PrincipalType": {"Ref": "<PrincipalTypeParameter>"},
        "PrincipalId": {"Fn::GetAtt": ["<GroupLogicalId>", "GroupId"]},
        "TargetType": {"Ref": "<TargetTypeParameter>"},
        "TargetId": {"Ref": "<TargetIdParameter>"},
        "DeletionStrategy": {"Ref": "<DeletionStrategyParameter>"},
        "DuplicationStrategy": {"Ref": "<DuplicationStrategyParameter>"}
      }
    }
  }
}
```

- `PrincipalId` 取自Group的 `GroupId` 时，`PrincipalType` 必须为 `Group`；主体为用户时改用 `{"Fn::GetAtt": ["<UserLogicalId>", "UserId"]}` 并把 `PrincipalType` 置为 `User`。
- 属性引用使ROS自动建立创建顺序依赖；Directory/Group/User挂 `Condition` 时，本资源及引用其 `UserProvisionId` 的输出必须挂同一（或等价成立）条件；条件不成立的分支若仍需预置，相应ID只能由调用方提供的既有资源ID参数经 `Ref` 传入。条件不放宽七个必填属性与枚举约束，`PrincipalId` 仍须与 `PrincipalType` 匹配。
- 目录、主体均已存在且ID由调用方提供时，七个属性全部经 `Ref` 接对应String参数，不引入未要求的资源。

## 输出与未核实细节

- 已核实输出：`UserProvisionId`，经 `{"Fn::GetAtt": ["<UserProvisionLogicalId>", "UserProvisionId"]}` 在Outputs中暴露为预置配置标识；本资源 `Ref` 的返回值未核实，输出标识时优先使用该属性。
- 未核实项（策略各取值详细语义、`User` 分支的 `PrincipalId` 格式、`Description` 长度上限、其余属性与条件必选项、目标账号组织前提）：使用前查官方schema（ROS `GetResourceType` 元数据或上方资源定义页）；不得凭记忆写入或臆造字段、取值与层级。
- 模板层面能确定的是配置是否完整合法：七个必填属性齐全、`DeletionStrategy`/`DuplicationStrategy`/`PrincipalType`/`TargetType` 枚举取值在各自允许范围内、`PrincipalId` 与 `PrincipalType` 配对、`Ref`/`Fn::GetAtt` 目标合法、`Condition` 名与 `Conditions` 定义一致；这些都不代表云端同步已完成。
- 云端同步结果（如目标账号中RAM用户的创建情况）不在模板校验范围内；本页不提供未核实的控制台或API检查步骤。

字段与约束的查询入口见[主入口](knowledge://clouds/aliyun/products/cloudsso/cloudsso.md)。
