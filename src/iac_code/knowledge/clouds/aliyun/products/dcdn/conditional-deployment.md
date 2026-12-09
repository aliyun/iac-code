# 环境切换与输出引用

产品入口见[全站加速 DCDN](knowledge://clouds/aliyun/products/dcdn/dcdn.md)。本页说明复用与按环境条件创建加速域名并引用其输出；交付前的资料核对与校验见[配置核对与故障回退](knowledge://clouds/aliyun/products/dcdn/verification-and-fallback.md)，条件与内建函数的通用用法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，输出属性以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)为准。

## 复用已有域名还是随栈新建

- 域名已在 DCDN 接入或由其他栈、控制台管理时，不要在本栈重复声明同一 `DomainName`；需要其 CNAME、ARN 等信息时经参数传入。
- 域名随本栈新建时声明 `ALIYUN::DCDN::Domain`，后续资源用 `Ref` 或 `Fn::GetAtt`（如取 `Cname`）引用它，由引用关系建立部署依赖。

## 按环境条件创建

- 用一个 String 参数携带 `AllowedValues` 枚举环境值，由调用方选择，不设默认值。
- 每个环境值定义一个条件：`Fn::Equals` 的第一个操作数 `Ref` 该参数，第二个操作数为对应环境字面量。调用方要求为每个环境值声明条件时，枚举里的每个值都要逐项写入，包括只用于跳过创建、没有任何资源或输出引用的环境值。
- 资源设置 `"Condition": "<条件名>"`；引用该资源属性的输出也设置相同 `Condition`，避免条件不成立时引用不存在的资源。

局部写法（占位符替换为实际名称）：

```json
"Use<环境名>": { "Fn::Equals": [ { "Ref": "<环境参数名>" }, "<环境值>" ] }
```

## 输出属性与引用

- 可用输出属性仅三个：`Arn`（加速域名的资源 ARN）、`Cname`（DCDN 分配的 CNAME 地址，用于业务域名解析接入）、`DomainName`（加速域名）。
- 取值写法 `{"Fn::GetAtt": ["<资源逻辑ID>", "<输出属性>"]}`：第一个元素必须是已声明资源的逻辑 ID，第二个必须是上述属性之一。
- `Ref` 与 `Fn::GetAtt` 的合法目标集合不同，不得混用：`Ref` 可指向已声明资源、参数或伪参数（如 `ALIYUN::StackId`）；`Fn::GetAtt` 只能取已声明资源的合法属性，不能对参数或伪参数取属性。

最短输出片段：

```json
"<输出名>": { "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "Arn"] } }
```

## 易错边界

- 条件资源被无条件输出引用：条件不成立时资源不存在，输出引用失败；输出必须带相同条件。
- 调用方要求逐值声明条件时，只给会创建资源的环境值写条件，漏掉跳过类环境值的条件定义。
- `Fn::GetAtt` 属性名不在 `Arn` / `Cname` / `DomainName` 内，或把参数、伪参数当作取属性的目标。
