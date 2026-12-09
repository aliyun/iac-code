# 配置核对与故障回退

产品入口见[全站加速 DCDN](knowledge://clouds/aliyun/products/dcdn/dcdn.md)。本页说明确认 `ALIYUN::DCDN::Domain` 字段与输出时的资料核对顺序、离线与在线校验的分工，以及联网失败时如何继续交付；条件创建与输出引用写法见[环境切换与输出引用](knowledge://clouds/aliyun/products/dcdn/conditional-deployment.md)。

## 资料核对顺序

1. 先读产品入口与相关专题，以及 ROS 通用页（模板最佳实践、参数规范），确认已有结论是否已经覆盖当前问题。
2. 再看调用方给出的约束与随任务提供的官方摘录：调用方明确指定的属性、取值与引用写法优先于知识库中的示例写法。
3. 仍有字段级疑问（列表项嵌套结构、枚举取值、某个输出是否存在）时，用 ROS `GetResourceType`（`ResourceType=ALIYUN::DCDN::Domain`）取当前 schema，它是属性层级的判定依据。
4. 说明性内容再核对[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)直链。泛化文档搜索不能替代直链与 `GetResourceType`，不要当作首选核对入口。

## 离线校验（始终执行）

- 用本地 JSON 解析器（如 Python `json` 模块）确认模板可解析，不依赖联网工具做语法检查。
- 结构：版本字段、显式 `Properties` 等通用模板规则按[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)核对；DCDN 必填 `DomainName`、`Sources` 齐备，`Sources` 不超过 20 项且每项含 `Type`、`Content`（见[域名接入与回源配置](knowledge://clouds/aliyun/products/dcdn/domain-onboarding.md)）。
- 引用：`Ref` 与 `Fn::GetAtt` 的目标存在且合法，输出属性属于已确认集合（见[环境切换与输出引用](knowledge://clouds/aliyun/products/dcdn/conditional-deployment.md)）。
- 回读文本确认写入结果与预期一致，再判断是否还需要联网核对。

## 在线校验（可用时补充）

- 先用 `GetResourceType`（`ResourceType=ALIYUN::DCDN::Domain`）核对属性与输出，再用 `ValidateTemplate` 校验模板。
- 离线校验通过只证明 JSON 与结构合法；在线校验通过也只证明模板被服务接受，都不代表部署、库存、权限或运行时健康已验证。

## 临时故障与重试

- 先分类：DNS 解析失败、连接超时、服务端临时不可用属于临时故障；资源类型不存在、属性名非法、参数校验不通过属于确定性错误。
- 临时故障：短暂等待后对同一调用重试一次；仍失败就停止联网尝试，改用已核实的知识库内容与官方摘录继续交付，并标注未确认字段和失败原因。文档站点不可达不等于属性或接口不受支持。
- 确定性错误：不要重复重试，回到 `GetResourceType` 或官方资源文档核对类型、属性名与取值后再改模板。
- 联网校验没有执行成功时，不得宣称校验已通过，也不得把临时失败写成产品限制。

## 易错边界

- 把文档抓取或搜索失败当成属性不存在，进而删掉合法属性或改写资源结构。
- 在无网络环境里反复重试联网检索，消耗预算却没有推进离线校验与交付。
- 用离线 JSON 合法或模板结构正确，推断云端一定可以部署。
