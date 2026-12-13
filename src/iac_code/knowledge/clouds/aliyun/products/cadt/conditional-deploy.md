# 按条件选择查询与部署

## 适用场景

需要按环境或分支决定是否查询模板、是否创建应用时，用参数加 `Conditions` 在同一份模板内控制，而不是生成多份模板。此为通用 ROS 模板能力，不是 CADT 产品级限制；条件名、参数名与取值以调用方指定为准。条件语法见[Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)与[Fn::Equals](https://help.aliyun.com/zh/ros/user-guide/function-equals)。

## 配置判断

- 用 String 参数加 `AllowedValues` 列出全部合法取值，取值顺序与名称按调用方要求。
- 每个分支在 `Conditions` 中声明一个 `Fn::Equals` 条件。`Fn::Equals` 比较两个值是否相等，操作数顺序按调用方要求保留；调用方要求为每个取值声明条件时逐项写入，即使某分支当前没有资源或输出引用，也保留该条件声明。
- 资源与输出通过 `Condition` 绑定条件；输出引用带条件的资源时，应给输出绑定相同条件，避免条件不成立时输出引用未创建的资源。
- 数据源与应用可分别绑定各自条件，实现某环境只查询、另一环境查询并创建等组合；“跳过”分支不声明资源，也不要让输出引用被条件排除的资源。

最短片段（条件声明与输出绑定，名称均为占位符，交付时逐字替换；操作数顺序以调用方要求为准）：

```json
"UseEnvA": { "Fn::Equals": [ { "Ref": "EnvParam" }, "env-a" ] }
```

```json
"TemplateIdResult": { "Condition": "UseEnvA", "Value": { "Fn::GetAtt": ["TemplateQuery", "TemplateId"] } }
```

资源侧绑定写作 `"Condition": "UseEnvA"`。

## 校验要点

- 使用的 `Condition` 必须已在 `Conditions` 中声明；`Fn::Equals` 的函数与操作数顺序按调用方要求逐项核对。
- 条件不成立的资源不创建，其输出也不得被无条件引用。
- 条件只控制是否创建/查询，不改变资源本身的必填属性约束，见[创建 CADT 应用](knowledge://clouds/aliyun/products/cadt/create-application.md)与[查询 CADT 模板](knowledge://clouds/aliyun/products/cadt/query-template.md)。
