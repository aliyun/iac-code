# SAE 资源字段核对与查询重试

## 何时采用

编写或排查 SAE 相关 ROS 模板时遇到：本知识库未覆盖的字段、版本差异、官方描述或枚举被截断、任务必需但未确认的约束。

## 查证顺序

1. 先读 SAE 知识库各页与会话随附的离线官方资料；来源 URL 仅记录出处，不需要联网抓取。
2. 查 ROS 资源 schema：用当前会话提供的阿里云 API 工具调用 `GetResourceType`，调用形状为 `product="ros"`、`action="GetResourceType"`、`params={"ResourceType": "<目标资源类型>"}`（如 `ALIYUN::SAE::Namespace`、`DATASOURCE::SAE::Namespace`）。工具名以当前会话工具列表为准（技能文档记为 `aliyun_api`，也有会话提供 `aliyun_api_doc`），只调用列表中实际存在的工具。
3. 用 `aliyun_doc_search`（ROS 文档 `category_id=28850`）补充检索。
4. 摘要仍不够时，用 `web_fetch` 获取官方完整文档：
   - `ALIYUN::SAE::Namespace`：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422>
   - `DATASOURCE::SAE::Namespace`：<https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace>

## 失败处理与重试

- 临时性失败（API 元数据暂不可用、DNS 解析失败等）：短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障，并基于已核实的离线知识继续，不得据此判定 API 不受支持或文档不存在。
- 文档搜索因网络或名称解析失败：改用离线资料，不反复重试网络请求。
- 仍无法确认：在交付说明中明确注明，并给出查询入口（`GetResourceType` 或上述官方定义链接），不猜测取值。

## 证据边界

- 被截断的描述或仅给出部分取值的摘录只能称为常见示例，不能写成完整枚举或校验白名单；以官方 schema（如 `AllowedValues`）与完整文档为准。
- 离线知识与 schema 查询不代表库存、权限、部署结果或运行时健康已验证，交付中不得作此类承诺。
