# 核对字段约束与未知边界

本页说明何时离开 Flink 产品摘要去核对官方 schema，以及如何避免把不完整摘录或产品文档推断成 ROS 字段约束。

## 何时采用

- 主参考或专题未覆盖某个字段、嵌套子字段、枚举、pattern 或版本差异。
- schema 摘录与产品文档解释冲突，或需要确认字段必填性、取值范围与输出属性。
- 需要区分“产品能力说明”与“ROS 资源 schema 约束”，避免用业务文档替代字段定义。

## 查询顺序

1. 先读[主参考](knowledge://clouds/aliyun/products/flink/flink.md)，确定资源选择、依赖方向和需要进入的专题。
2. 对 ROS 字段必填性、类型、嵌套结构、`AllowedValues`、`AllowedPattern` 与 `Fn::GetAtt` 输出，优先核对目标资源 schema。
3. 对产品能力、适用场景、操作语义或使用说明，检索[产品指南](https://help.aliyun.com/zh/flink/)；产品文档解释业务语义，不用它替代资源 schema 的字段约束。
4. 官方 URL 是出处记录；若需要核对原文，优先使用已提供的官方摘录，再访问对应页面。

## 使用边界

- 只采纳有官方 schema 或官方产品文档支撑的规则；非官方示例只能作为线索，不能替代字段定义。
- 摘录或样例只给出部分取值时，称为常见示例，并链接官方完整定义；不要写成完整枚举或校验白名单。
- `ResourceSpec` 子字段、`Duration` 与 `PricingCycle` 的完整组合、`PromotionCode` 与 `UsePromotionCode` 的联动约束未在离线摘录中完整给出，使用前查询目标 schema，不做推断。
- 临时查询失败只说明当次证据不可用，不说明资源类型、字段或 API 不受支持；不要把失败转写为产品约束，也不要虚构枚举、pattern 或嵌套结构。

## 容易踩的坑

- 用产品指南字段名推断 ROS 层级；应查目标资源 schema。
- 把官方摘录中的部分取值当作完整白名单。
- 在 schema 与产品文档冲突时优先采用业务文档而非 schema。
- 因一次查询失败而删除资源类型或字段。
- 忽略适用条件，把某个环境或场景的取舍推广为产品全局限制。

## 官方来源

- `ALIYUN::Flink::Instance` schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770>
- `ALIYUN::Flink::Namespace` schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-namespace#concept-a20e593>
- 产品指南：<https://help.aliyun.com/zh/flink/>
