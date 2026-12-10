# 按环境条件创建加速域名

何时采用：同一 ROS 模板需要在不同环境或开关下选择性接入 DCDN 域名（例如仅某环境创建、其他环境跳过），而不是为每个环境维护一份模板。产品用途与选型见[全站加速 DCDN 主入口](knowledge://clouds/aliyun/products/dcdn/dcdn.md)。

## 组合方式

1. 一个 `String` 模式参数携带 `AllowedValues` 枚举各环境值，值由调用方提供、不设默认；参数规范见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
2. 每个环境声明一个条件，常见写法为 `Fn::Equals` 比较模式参数与环境字面量（模式参数的 `Ref` 在前，环境字面量在后）：

```json
"<环境条件名>": { "Fn::Equals": [ { "Ref": "<模式参数名>" }, "<环境值>" ] }
```

3. 在资源定义顶层设置 `"Condition": "<环境条件名>"`（与 `Type`、`Properties` 同级）；`Outputs` 中引用该资源属性的项也设置同一条件：

```json
"<输出名>": {
  "Condition": "<环境条件名>",
  "Value": { "Fn::GetAtt": ["<域名逻辑ID>", "Arn"] }
}
```

以上为结构示意片段，占位符替换为实际名称；条件部署与内建函数的通用用法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 依赖什么

- 域名与源站仍满足必填约束，传参与源站复用方式见[接入加速域名与配置回源](knowledge://clouds/aliyun/products/dcdn/add-accelerated-domain.md)。
- 各环境若使用不同加速区域，`Scope` 的账号适用限制同样生效，见[选择加速区域与可选能力](knowledge://clouds/aliyun/products/dcdn/choose-scope-and-options.md)。

## 容易踩的坑

- 输出漏挂条件：条件不成立时资源未创建，`Fn::GetAtt` 会引用不存在的资源；资源与输出必须挂同一条件。
- 传入的模式值不在参数 `AllowedValues` 内，参数校验直接失败。
- 条件只控制资源是否创建，不改变属性约束：被创建的环境中 `DomainName`、`Sources` 仍必填且须合法。
