# 核对资源定义与查询故障处理

## 何时采用

对 `ALIYUN::HBR::Vault`、`DATASOURCE::HBR::Vault` 的字段、枚举、条件必填或输出属性拼写不确定，或离线摘要有截断、查询工具报错时，按本页顺序核对与处理。

## 查询顺序与工具选择

1. 先读[产品入口](knowledge://clouds/aliyun/products/hbr/hbr.md)与本地专题，确认资源类型拼写、必填属性与常用输出。
2. 仍不确定时，用 `aliyun_api` 查目标资源 schema：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；当前环境未暴露 `aliyun_api` 但提供 `aliyun_api_doc` 文档工具时，可用其核对同一 schema。ROS 资源类型元数据是全局资源，任查一个地域结果相同，不必遍历地域。
3. 不熟悉的资源类型或使用条件用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不够时用 `web_fetch` 获取完整官方文档。
4. 在线工具都不可用时，仅用已核实的离线知识完成生成与离线核对，并在交付说明中注明未执行在线查询与云端校验；不得因工具不可用而臆造字段或宣称校验已通过。

## 语法校验

有 `aliyun_api` 工具时，可用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": "<本地模板文件路径>"})` 做 ROS 语法校验；`TemplateURL` 支持传当前工作目录内的本地文件路径，工具自动读取文件内容，避免把大模板正文直接作为参数传入。校验通过仅证明模板语法与结构正确，不代表云端库存、权限、部署或运行时健康已验证；工具不可用时执行离线 JSON 解析与结构核对，并注明未执行云端校验。

## 故障区分

- 临时错误（如元数据服务暂不可用、域名解析失败）：短暂等待后对同一调用重试一次；仍失败则报告临时故障，回退到已核实的离线知识继续工作。不得把临时失败当作 API 不支持，也不得据此臆造字段。
- 字段或结构校验类错误不是临时错误：先分析原因，必要时查 `GetResourceType` schema，修正后再提交；不得反复原样重试同一份未修复的内容。

## 官方核对入口

- [ALIYUN::HBR::Vault 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-vault)
- [DATASOURCE::HBR::Vault 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)
- [云备份产品文档](https://help.aliyun.com/zh/cloud-backup/)
