# 核对队列字段与官方定义

本页是 `ALIYUN::MNS::Queue` 与 `DATASOURCE::MNS::Queue` 字段核对的操作决策页：何时查、按什么顺序查、用什么工具、失败怎么判断。

## 何时采用

- 离线摘要未覆盖、描述被截断或疑似存在版本差异的字段（[创建专题](knowledge://clouds/aliyun/products/mns/queue-create.md)与[查询专题](knowledge://clouds/aliyun/products/mns/queue-query.md)已逐项标注未确认项），写入模板前按本页顺序核对。
- 不得凭字段名或 API/SDK 参数推断 ROS 属性层级与取值；无法确认时在交付说明中显式注明，不臆造取值或嵌套层级。

## 证据判定

- 结构化约束（Range / Length / AllowedValues）与截断的自然语言描述不一致时，以结构化约束为准（如 `DelaySeconds` 以 Range 0–604800 为准）。
- 摘录或样例只给出部分取值时，视为常见示例并链接官方完整定义，不得写成完整枚举或校验白名单。
- API 元数据临时不可用（“temporarily unavailable”）或文档访问名称解析失败（如 Errno -3）属瞬时故障，不代表 API 或资源不受支持：退回离线核对并在交付说明中如实注明，不据此下产品结论。

## 查询顺序与工具选择

1. 先读[产品入口](knowledge://clouds/aliyun/products/mns/mns.md)与随任务提供的离线官方产品知识；再查仓库内资源定义（如有）。
2. 仍未覆盖时，先核对当前会话的工具列表，再选择查询方式：
   - 实际调用 `GetResourceType` 需要云 API 执行工具（如 `aliyun_api`，传 `product="ros"`、`action="GetResourceType"`、`params={"ResourceType": "<资源类型>"}`）。工具列表中没有此类工具时，在线 schema 查询不可用：直接退回离线核对并在交付说明中注明，不要反复试探或猜测工具签名。
   - `aliyun_api_doc` 仅按 product/action 查询 API 文档，不接受 `ResourceType` 等业务参数，不能替代实际 `GetResourceType` 调用获取具体资源的 schema。
   - `aliyun_doc_search` 检索官方文档，可用于核对资源属性与语义（ROS 可传 `category_id=28850`，以当前会话工具说明为准）。
3. 官方 URL 仅记录出处，离线环境不需要访问网络。在线模板校验等通用 ROS 交付步骤见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，不在本页展开。

## 官方查询入口

- 产品文档主页：<https://help.aliyun.com/zh/mns/>
- 产品概述：<https://help.aliyun.com/zh/mns/product-overview/what-is-mns>
- `ALIYUN::MNS::Queue`：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-queue#concept-188112>
- `DATASOURCE::MNS::Queue`：<https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queue>
