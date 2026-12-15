# 为项目配置角色授权

本专题对应 ROS 资源 `ALIYUN::MaxCompute::Role`，字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-role)。

## 何时采用

需要在 MaxCompute 项目内定义可授权的角色时声明 Role；角色必须依附于已存在或同栈创建的项目，仅创建项目不需要 Role。必填属性为 `ProjectName`（目标项目名）、`RoleName`（项目内角色名）、`Type`（角色类型）。`RoleName` 的命名约束未在离线官方摘要给出，需要确认时查询官方资源定义，不臆造命名规则。

## 角色类型与授权方式怎么选

- `Type` 仅取 `Admin` 或 `Resource`：`Admin` 为管理员角色，可授予管理相关权限；`Resource` 为资源角色。按授权目标选择，取枚举之外的值会校验失败；两类角色的完整权限语义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-role)为准，不在本页推断。
- 授权载体按授权方式选择：`Acl`（map）是访问控制列表，`Policy`（map）是权限策略文档。官方口径为「使用 `Policy` 授权时 `Acl` 非必填，使用 `Acl` 授权时 `Policy` 非必填」；两者在 schema 中均为可选，不要夸大为严格互斥或必填其一。
- `Acl`、`Policy` 的内部子字段未在离线摘要展开，写入前查官方资源定义，不凭字段名或 API/SDK 参数推断 ROS 嵌套层级。

## 依赖什么：项目关联与创建顺序

`ProjectName` 须与目标项目的 `Name` 一致；Role 没有指向 Project 资源 ID 的属性，仅通过项目名关联。项目名拼写不一致会导致角色落错项目或创建失败，同栈场景优先用输出引用消除手工同步：

- 复用已有项目：`ProjectName` 直接传项目名字符串，或 `Ref` 已声明的 String 参数；模板中不声明 Project 资源。
- 同栈创建项目：`ProjectName` 使用 `{"Fn::GetAtt": ["<项目逻辑ID>", "Name"]}`（`Name` 是 [Project](knowledge://clouds/aliyun/products/maxcompute/project-provisioning.md) 文档明确的输出）。该引用同时建立隐式依赖，ROS 先创建项目再创建角色。
- 让 Role 的 `ProjectName` 与 Project 的 `Name` 引用同一个 String 参数，只保证名称一致，不建立创建顺序依赖；需要保证先项目后角色时用 `Fn::GetAtt` 写法。

最短局部片段（占位符，非完整模板；逻辑 ID、参数名以实际业务为准）：

```json
"<角色逻辑ID>": {
  "Type": "ALIYUN::MaxCompute::Role",
  "Properties": {
    "ProjectName": { "Fn::GetAtt": ["<项目逻辑ID>", "Name"] },
    "RoleName": { "Ref": "<角色名参数>" },
    "Type": "<AdminOrResource>"
  }
}
```

## 输出与条件创建边界

- Role 的文档输出属性为 `ProjectName`、`RoleName`；没有 `Name` 输出，`Fn::GetAtt` 不得获取未列出的属性。
- `Ref` 的合法目标是已声明的资源、参数与支持的 ROS 伪参数；`Fn::GetAtt` 只能作用于已声明资源的文档输出属性，对参数或伪参数取属性是非法表达式；两个函数的合法目标集合不同，不得混用。
- 角色按条件创建时，在 `Conditions` 中定义条件（如 `Fn::Equals` 比较参数取值与期望值），资源通过 `Condition` 字段关联条件；引用该角色属性的输出应挂与资源相同的条件，避免条件不成立时取不到属性。
