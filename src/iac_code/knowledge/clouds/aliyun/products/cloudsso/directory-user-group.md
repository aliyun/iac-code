# 云SSO 目录、用户与用户组管理

[云SSO（CloudSSO）](knowledge://clouds/aliyun/products/cloudsso/cloudsso.md) 的专题：在ROS模板中创建并管理目录、用户组与用户（`ALIYUN::CloudSSO::Directory` / `ALIYUN::CloudSSO::Group` / `ALIYUN::CloudSSO::User`）。身份已存在时不创建这三类资源，直接引用既有ID；成员关系见[把用户加入用户组](knowledge://clouds/aliyun/products/cloudsso/user-group-membership.md)。

## 复用既有身份与同栈创建

- 目录是云SSO身份的容器，用户、用户组与成员关系都归属于一个目录。
- 目录/用户/用户组已存在：ID由调用方经String参数用 `Ref` 提供；`Group`/`User` 均必填 `DirectoryId`，指向已存在的目录，同一目录内两者必须一致（通常 `Ref` 同一参数）。
- 同栈创建：`Directory` 不依赖 `Group`/`User`；`Group`/`User` 的 `DirectoryId` 经 `{"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]}` 引用目录，ROS据此自动建立创建顺序依赖。
- `Group` 与 `User` 的Properties互不引用，无属性级依赖，可并列声明；共同依赖是同一目录ID。仅声明两者不会建立「用户属于组」的成员关系。
- 目录名全局唯一：复用既有目录时不要再声明 `Directory` 重复创建，直接引用其目录ID。

## 会改变设计结论的属性约束

### ALIYUN::CloudSSO::Directory（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-directory)）

- 已核实属性仅 `DirectoryName`（可选string），无必填项；其余属性以官方资源定义为准。
- `DirectoryName` 全局唯一（区别于 `UserName`/`Email` 的目录内唯一），仅可含小写字母、数字、连字符（-）；命名规则的其余禁止项与长度上限在文档摘录中未完整给出，需要时查官方资源定义，不要凭记忆补写。
- 未声明 `DirectoryName` 时的服务命名行为未核实；需要固定名称时显式声明，不要假设默认名生成规则。
- 输出 `DirectoryId`（`Fn::GetAtt`），可作为同模板 `Group`/`User`/`UserToGroupAddition` 的 `DirectoryId` 来源或在Outputs中暴露；`Ref` 对该资源的返回值未核实，输出目录标识时用 `Fn::GetAtt`。

### ALIYUN::CloudSSO::Group（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-group)）

- 必填 `DirectoryId`（已存在目录ID）、`GroupName`；`GroupName` 满足 `AllowedPattern: ^[a-zA-Z0-9._-]{1,128}$`（字母、数字、`_` `-` `.`，最长128字符，不允许 `@`）。
- 可选 `Description` 最长1024字符（`Length.Max: 1024`）。
- 输出 `GroupId`（`Fn::GetAtt`），是成员关系 `UserToGroupAddition` 的 `GroupId`、以及以组为主体的授权/预置 `PrincipalId` 的来源。
- 用户组没有成员属性：增减成员不改 `Group`，改成员关系资源。

### ALIYUN::CloudSSO::User（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-user)）

- 必填 `DirectoryId`、`UserName`；`UserName` 目录内唯一、创建后不可更改（不要计划通过更新模板改名），满足 `AllowedPattern: ^[a-zA-Z0-9@._-]{1,64}$`（比 `GroupName` 多允许 `@`，上限64字符）。
- 可选属性：`Description` ≤1024、`DisplayName` ≤256、`Email` 目录内唯一且≤128、`FirstName`/`LastName` ≤64；`Status` ∈ {`Enabled`, `Disabled`}，`Enabled`（启用用户登录）为服务默认值，`Disabled` 禁用登录。需要禁用登录时显式声明 `Status`，不要依赖默认值。
- 输出 `UserId`（`Fn::GetAtt`），是成员关系 `UserToGroupAddition` 的 `UserId`、以及以用户为主体的授权/预置 `PrincipalId` 的来源。

三套命名规则的字符集、长度上限与唯一性范围（全局 vs 目录内）不同，正则不得混用。三类资源 `Ref` 的返回值均未核实，输出标识时优先使用上述 `Fn::GetAtt` 属性；其余属性与其他部署模式的条件必选项以官方资源定义为准。

`Ref` 目标须为已声明资源、已声明参数或支持的ROS伪参数（如 `ALIYUN::StackId`）；`Fn::GetAtt` 只能获取已声明资源的合法属性，不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，须分别核对，通用规则见共享Wiki [ROS模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 条件部署的依赖链

- Directory挂 `Condition` 时，经 `Fn::GetAtt` 取其 `DirectoryId` 的 `Group`/`User` 必须挂同一（或等价成立）条件，否则条件不成立时会引用未创建资源的属性；引用这些资源的输出同理。
- 条件不成立的分支若仍需管理组/用户，该分支资源的 `DirectoryId` 只能由调用方提供的既有目录ID参数经 `Ref` 传入；按环境/模式分支时各分支声明互斥条件。
- 条件只决定是否创建，不放宽约束：条件成立时必填属性仍须齐全，命名与唯一性要求不变。
- 无条件创建需求时不主动添加条件。

最短局部片段（占位符，非完整模板）：资源与依赖它的输出挂同一 `Condition`，条件不成立时两者均不创建：

```json
{
  "Conditions": {
    "<CreateDirectoryCondition>": {"Fn::Equals": [{"Ref": "<CreateDirectoryFlag>"}, "true"]}
  },
  "Resources": {
    "<DirectoryLogicalId>": {
      "Type": "ALIYUN::CloudSSO::Directory",
      "Condition": "<CreateDirectoryCondition>",
      "Properties": {"DirectoryName": {"Ref": "<DirectoryNameParameter>"}}
    }
  },
  "Outputs": {
    "<DirectoryOutput>": {
      "Condition": "<CreateDirectoryCondition>",
      "Value": {"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]}
    }
  }
}
```

## 易错边界与最短片段

- 目录必须已存在或由同模板Directory创建，不得假设凭空存在；`Group`/`User` 自身不创建目录。
- 可选属性未声明时由服务决定取值；需要确定行为时显式声明，不要假设未核实的默认值。
- 最短局部片段（占位符，非完整模板）：同模板并列创建用户组与用户，共用同一目录参数，取值须满足上文各自约束；目录随模板创建时 `DirectoryId` 改用 `{"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]}`：

```json
{
  "Resources": {
    "<GroupLogicalId>": {
      "Type": "ALIYUN::CloudSSO::Group",
      "Properties": {
        "DirectoryId": {"Ref": "<DirectoryIdParameter>"},
        "GroupName": {"Ref": "<GroupNameParameter>"}
      }
    },
    "<UserLogicalId>": {
      "Type": "ALIYUN::CloudSSO::User",
      "Properties": {
        "DirectoryId": {"Ref": "<DirectoryIdParameter>"},
        "UserName": {"Ref": "<UserNameParameter>"}
      }
    }
  },
  "Outputs": {
    "<GroupOutput>": {"Value": {"Fn::GetAtt": ["<GroupLogicalId>", "GroupId"]}},
    "<UserOutput>": {"Value": {"Fn::GetAtt": ["<UserLogicalId>", "UserId"]}}
  }
}
```

字段与约束的查询入口见[主入口](knowledge://clouds/aliyun/products/cloudsso/cloudsso.md)。
