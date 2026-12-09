# 按环境启用证书资源

返回 [SSL 证书（CAS）产品入口](knowledge://clouds/aliyun/products/cas/cas.md)。

用环境开关决定是否创建证书资源（如仅某一环境上传证书、其余环境跳过）时，按以下方式组织条件、资源与输出。条件部署的通用结构见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 开关参数与条件

1. 声明 String 开关参数，用 `AllowedValues` 枚举全部环境值，取值由调用方提供。
2. 在 `Conditions` 中为每个环境值用 `Fn::Equals` 定义条件：第一个操作数 `Ref` 开关参数，第二个为对应环境值，如 `{"Fn::Equals": [{"Ref": "<环境参数名>"}, "<环境值>"]}`。
3. 资源通过 `Condition` 字段挂载对应条件。
4. 依赖该资源的输出（`Fn::GetAtt` 或 `Ref`）挂载同一 `Condition`，避免条件为假时引用未创建的资源。

为每个环境值各声明一个条件时，跳过类环境可只声明条件、不挂载任何资源或输出；未被引用的条件不影响模板合法性。

## 敏感与长文本参数

证书内容与私钥的参数化提供及私钥保护见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)。

## 参数 AssociationProperty 的取舍

`AssociationProperty` 是 `Parameters` 下对应参数定义内的元信息（控制台候选值关联），不是资源属性，取值必须有官方来源，不得猜测：

- CAS 的 PEM 长文本参数（`Cert`、`Key`）与证书名称、环境开关等短字符串参数，官方文档均未给出可用的关联取值，不得凭字段用途或文本长度推断（如假定长文本对应某个多行输入关联值）。
- 通用参数规范可能要求所有参数添加该元信息，但无官方来源取值时不得编造：无明确需求时省略 `AssociationProperty`，保留 `Label` 与参数分组，并如实说明该值未确认。
- 需要确认时检索 ROS 官方参数文档中对应产品的 `AssociationProperty` 说明；仍无法确认则如实标注未确认，不得编造。

参数 `Label` 与分组按 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md) 执行。
