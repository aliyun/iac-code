# 创建发信域名（ALIYUN::DirectMail::Domain）

## 何时采用

- 新业务或新环境需要独立的发信域名，且希望由 ROS 栈管理域名的创建与后续维护。
- 域名已存在、只需读取信息或作输出时，不要重复创建，改用[查询与复用已有发信域名](knowledge://clouds/aliyun/products/directmail/domain-lookup.md)。
- 需要按环境或开关决定是否创建时，见[按环境条件启用发信资源](knowledge://clouds/aliyun/products/directmail/conditional-resources.md)。

## 依赖与前提

- 必填输入仅 `DomainName`（string）：域名名称，可写字面量，或 `Ref` 引用已声明的 String 参数。官方摘要未给出长度、格式等校验规则，需要精确约束时查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378)，不臆造格式限制。
- 官方摘要确认的输入属性只有 `DomainName`；其他部署模式的条件必选项按同一官方定义核对，需要摘要之外的属性时先查官方 schema 再写入，不凭印象添加。
- 返回值中包含 DNS 记录与验证状态字段，表明域名投入使用前存在 DNS 配置与验证环节；具体配置步骤、验证要求与流程以[官方产品指南](https://help.aliyun.com/zh/direct-mail/)为准，ROS 创建成功本身不代表验证已通过。

## 资源依赖与常见组合

- 典型链路：创建域名 → 数据源按 `DomainId` 查询 → 查询结果作为栈输出。数据源用 `{"Fn::GetAtt": ["<域名资源逻辑ID>", "DomainId"]}` 引用本资源，既取到值，也建立先创建后查询的隐式依赖；手写域名 ID 字面量会丢失这一依赖。
- 本资源的 `Fn::GetAtt` 返回值与数据源完全一致，完整清单与常用字段见[查询专题](knowledge://clouds/aliyun/products/directmail/domain-lookup.md)，不在本页重复。

## 最小片段

常见示例，逻辑 ID 与参数名为占位符，实际使用时按任务指定名称替换：

```json
"<域名资源逻辑ID>": {
  "Type": "ALIYUN::DirectMail::Domain",
  "Properties": { "DomainName": { "Ref": "<域名参数名>" } }
}
```

## 易错边界

- 把创建成功当作域名已验证、可发信；验证状态是独立的输出字段，需另行核对。
- 输出属性拼写：官方为 `TracefRecord`，逐项对照[查询专题](knowledge://clouds/aliyun/products/directmail/domain-lookup.md)的共用返回值清单，不要按直觉改写拼写。
- 为资源添加官方摘要未确认的属性，或臆造 `DomainName` 的格式校验规则。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378
