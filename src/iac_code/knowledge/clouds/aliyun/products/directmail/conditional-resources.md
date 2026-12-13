# 按环境条件启用发信资源

## 何时采用

同一模板需要按环境或开关决定是否创建、查询发信域名时（例如一类环境创建并查询域名，另一类环境跳过），用字符串开关参数加 `Conditions`，再把条件挂到资源和输出上。开关取值集合由具体任务定义，本页只给常见写法，不构成完整枚举。

## 写法要点

- 开关参数为 String，用 `AllowedValues` 列出允许的环境值；需要为每个环境值声明条件时，在 `Conditions` 中用 `Fn::Equals` 比较，常见写法把开关参数的 `Ref` 放在第一操作数、环境值放在第二操作数：

```json
"Conditions": {
  "<条件名>": { "Fn::Equals": [ { "Ref": "<开关参数名>" }, "<环境值>" ] }
}
```

- `Condition` 字段分别设置在资源条目（`Resources.<逻辑ID>.Condition`）和输出条目（`Outputs.<输出名>.Condition`）上，取值必须是已声明的条件名。
- 受条件控制的资源，其相关输出必须带相同 `Condition`：条件不成立时资源不会创建，未加条件的输出引用其 `Fn::GetAtt` 会因引用不存在的资源导致栈失败。

## 本产品下的判断

- `DATASOURCE::DirectMail::Domain` 被条件跳过时，取其值的输出（如 `DomainId`）要同步加同一条件；跳过分支既不查询域名，也不输出其属性。
- 域名资源与数据源成对启用时，两者及其输出使用同一条件，保证“创建 → 查询 → 输出”链路整体出现或整体缺席；数据源的 `DomainId` 仍经 `Fn::GetAtt` 引用域名资源，见[创建发信域名](knowledge://clouds/aliyun/products/directmail/domain-create.md)与[查询与复用已有发信域名](knowledge://clouds/aliyun/products/directmail/domain-lookup.md)。
- 开关只控制是否查询（域名始终在栈外维护）时，条件只需作用于数据源及其输出，域名 ID 参数仍由调用方提供。

## 易错边界

- `Condition` 引用的条件名未在 `Conditions` 中声明。
- 资源加了条件而相关输出漏加同一条件，条件不成立时输出引用不存在的资源。
- 跳过分支仍保留对被跳过资源的 `Ref` / `Fn::GetAtt` 引用。

条件与函数的通用写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
