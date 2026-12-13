# 项目与角色的组建和引用

何时采用：编写或核对含 `ALIYUN::MaxCompute::Project`、`ALIYUN::MaxCompute::Role` 的 ROS 模板，决定复用已有项目还是同栈新建，或核对命名、授权方式与输出引用时。产品入口与选型结论见[MaxCompute 产品指引](knowledge://clouds/aliyun/products/maxcompute/maxcompute.md)；配置的创建前定稿、取值约束与参数接线见[项目配置的创建前定稿与更新边界](knowledge://clouds/aliyun/products/maxcompute/project-config-lifecycle.md)。

## 复用已有项目

- Role 的 `ProjectName` 直接传项目名字符串，或 `Ref` 已声明的 String 参数。
- Role 没有指向 Project 资源 ID 的属性，仅靠项目名关联；项目名是否正确、项目是否已存在，须由编写者在创建角色前自行确认。

## 同栈创建项目与角色

- `ProjectName` 使用 `{"Fn::GetAtt": ["<项目逻辑ID>", "Name"]}`：`Name` 是 Project 文档明确支持的输出属性，该引用同时建立隐式依赖，ROS 先创建项目再创建角色。
- 也可让 Role 的 `ProjectName` 与 Project 的 `Name` 引用同一个已声明的 String 参数，但只保证名称一致，不建立创建顺序依赖；需要保证顺序时用 `Fn::GetAtt` 写法。
- 仅创建项目、不需要角色授权时，不添加 Role 资源。

## 项目命名约束

- `Name`：必填，以小写字母开头，仅含小写字母、数字、下划线，总长 3–28；schema `AllowedPattern` 为 `^[a-z][a-z0-9_]{2,27}$`。大写开头、含连字符、长度不足或超限都会被校验拒绝，且创建后不可改名。
- `RoleName` 的命名 pattern 离线资料未给出，需要确认约束时查官方 schema，不臆造校验规则。
- `ChargeType`、`DefaultQuota`、`SupportSchemaLevels` 与项目属性的取值约束、创建前定稿要求及参数 `AllowedValues`/类型写法见[配置专题](knowledge://clouds/aliyun/products/maxcompute/project-config-lifecycle.md)。

## 角色类型与授权方式

- `Type` 必填：`Admin` 为管理员角色，可授予管理相关权限；`Resource` 为资源角色。按授权用途选择，超出这两个取值会被校验拒绝。
- `Acl`（访问控制列表）与 `Policy`（权限策略文档）均为 map、可选，官方口径为「用其一可不填另一」；按所选授权方式填写，不要夸大为互斥或必填其一。两者的内部子字段未在离线官方资料展开，使用前查[官方 Role 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-role)，不得凭字段名或 API/SDK 参数推断 ROS 嵌套层级。

## 引用与输出核对

- 文档明确支持的输出：Project 仅 `Name`；Role 为 `ProjectName`、`RoleName`。`Fn::GetAtt` 只取这些属性；Role 没有 `Name` 输出，对参数或伪参数取属性是非法表达式。
- 离线资料未确认 `Ref` 项目资源的返回语义，取项目名用 `Fn::GetAtt` 的 `Name`，不要用输入参数的回显代替资源返回值。

## 最短局部示例（占位符）

一份模板创建项目并为该项目定义角色授权。以下为占位符局部片段，不是完整模板；`<项目名参数>`、`<角色名参数>` 代表已声明的 String 参数，值由调用方提供，实际逻辑 ID、参数名与输出名以调用方指定为准：

```json
{
  "Resources": {
    "<项目逻辑ID>": {
      "Type": "ALIYUN::MaxCompute::Project",
      "Properties": { "Name": { "Ref": "<项目名参数>" } }
    },
    "<角色逻辑ID>": {
      "Type": "ALIYUN::MaxCompute::Role",
      "Properties": {
        "ProjectName": { "Fn::GetAtt": ["<项目逻辑ID>", "Name"] },
        "RoleName": { "Ref": "<角色名参数>" },
        "Type": "<AdminOrResource>"
      }
    }
  }
}
```

按所选授权方式补充 `Acl` 或 `Policy`；仅创建项目时不需要 Role 资源。

## 易错边界

- `Name` 违反命名 pattern、`Type` 超出 `Admin`/`Resource`，是常见校验失败原因。
- 把 `IpWhiteList`、名为 `Properties` 的属性、`Acl`、`Policy` 当字符串传值：它们是 map，应为 JSON 对象（参数接线见[配置专题](knowledge://clouds/aliyun/products/maxcompute/project-config-lifecycle.md)）。
- 共用项目名参数却期望创建顺序保证：顺序依赖来自 `Fn::GetAtt` 引用，不来自取值一致。
- 对 Role 使用 `Fn::GetAtt` 获取文档未列出的输出（如 `Name`）：非法表达式。
- 以为改模板更新栈就能切换计费或开启加密：这些属性创建后不可更新，需要另一套配置时按新建项目并同步 Role 的 `ProjectName` 规划，见[配置专题](knowledge://clouds/aliyun/products/maxcompute/project-config-lifecycle.md)。
