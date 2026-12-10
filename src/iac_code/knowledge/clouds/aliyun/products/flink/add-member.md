# 为项目空间添加成员

说明 `ALIYUN::Flink::Member` 的采用时机、输入来源、角色约束与易错边界。返回[实时计算Flink版](knowledge://clouds/aliyun/products/flink/flink.md)。

## 何时采用

工作空间（Instance）与项目空间（Namespace）均已存在、只需为项目空间新增成员并授予角色时采用；本资源只做成员授权，不创建实例或项目空间。同栈组合时顺序为 Instance → Namespace → Member。新增多个成员时，为每个成员分别声明一个 Member 资源。

## 输入与依赖来源

四个属性均为必填字符串：

- `Member`：成员的用户 ID，由调用方提供；不是成员显示名。
- `Namespace`：项目空间名称，长度 1–60（空串或超长不合法）。
- `Role`：成员角色，`AllowedValues` 为 `["EDITOR", "OWNER", "VIEWER"]`，区分大小写。
- `Workspace`：工作空间 ID，至少 1 个字符。

复用已有资源与同栈创建的选择：工作空间与项目空间均已存在时，四个输入全部由 String 参数经 `Ref` 传入，模板内没有同栈依赖可建立，不需要也不应为了“体现依赖”额外声明 Instance/Namespace；同栈创建时，`Workspace` 写 `{"Fn::GetAtt": ["<实例逻辑ID>", "WorkspaceId"]}`，`Namespace` 写 `{"Fn::GetAtt": ["<命名空间逻辑ID>", "Namespace"]}`，引用同时建立隐式依赖。

最短局部片段（占位符，非完整模板；存量环境输入全由参数传入）：

```json
"<成员逻辑ID>": {
  "Type": "ALIYUN::Flink::Member",
  "Properties": {
    "Member": { "Ref": "<成员用户ID参数>" },
    "Namespace": { "Ref": "<项目空间名称参数>" },
    "Role": { "Ref": "<角色参数>" },
    "Workspace": { "Ref": "<工作空间ID参数>" }
  }
}
```

## 输出

唯一输出属性为 `MemberInfo`；其内部结构未在官方摘录中展开，取值路径使用前查询[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-member)。`Ref` 对该资源的返回值语义未在官方摘录中核实，以官方资源定义为准。

## 操作判断

- 既有环境：四个输入全部由参数传入，只声明 Member，不需要补建 Instance/Namespace。
- 同栈创建：先 Instance，再 Namespace，最后 Member；`Workspace` 与 `Namespace` 分别取上游输出属性，形成依赖链。
- 多成员：每个用户单独声明一个 Member 资源，不要合并多个 ID。
- 约束分层：`Role` 枚举与 `Namespace`、`Workspace` 长度由资源侧 schema 校验，经参数传入同样必须满足；参数侧未加约束不等于资源侧放宽。

## 易错边界

- `Role` 只接受大写枚举；小写或自造角色不合法。
- `Member` 是单个用户 ID，不是列表；不要把多个用户 ID 合并进一个取值。
- `Workspace`（工作空间 ID）与 `Namespace`（项目空间名称）是不同输入，不要互填，也不要把实例名或项目空间名当作工作空间 ID。
- 本资源的 `Namespace` 仅有长度约束记录；`ALIYUN::Flink::Namespace` 资源上同名属性的 `AllowedPattern` 不是本资源的约束，不要互相套用。
- `MemberInfo` 仅属于 Member；`InstanceId`、`OrderId`、`WorkspaceId` 不属于 Member，Instance 与 Namespace 也没有 `MemberInfo`。
- 只声明 Member 的模板中，对未声明的 Instance/Namespace 写 `Fn::GetAtt` 不合法，需要标识时改由参数传入。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-member
