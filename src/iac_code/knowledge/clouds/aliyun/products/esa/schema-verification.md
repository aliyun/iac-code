# 校验 ESA 资源 schema 与模板

返回主入口：[边缘安全加速 ESA](knowledge://clouds/aliyun/products/esa/esa.md)。

## 何时采用

出现以下情况时使用本页：ESA 资源字段未在主入口或资源专题覆盖、离线摘录不完整或互相冲突（如 `ALIYUN::ESA::Kv` 的 `Expiration` / `ExpirationTtl` 语义错位）、需要确认其他 ESA 资源类型（如命名空间）是否存在可用的 ROS 资源与输出属性、需要选择离线或云端模板校验方式。不要把工具失败当作资源不存在，也不要用推断补齐官方 schema。

## 查询顺序

1. 先读主入口与对应资源专题，再读官方资源定义：[ALIYUN::ESA::Kv](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)、[ALIYUN::ESA::Page](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page)。来源 URL 只记录出处，离线核对不需要联网访问。
2. 仍未覆盖或存在冲突时，若环境暴露 `aliyun_api`，查询 ROS 资源 schema：

   ```python
   aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::ESA::Kv"})
   aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::ESA::Page"})
   ```

3. 需要产品文档语境时，若环境暴露文档搜索工具，用资源类型或主题作为关键词：

   ```python
   aliyun_doc_search(keywords="ALIYUN::ESA::Kv", category_id=28850)
   aliyun_doc_search(keywords="ALIYUN::ESA::Page", category_id=28850)
   ```

4. 环境未暴露 `aliyun_api` 但暴露 `aliyun_api_doc` 等文档查询工具时，先用可用工具核对官方文档；再不可用则退回已记录的官方 URL 与本目录知识做离线核对，并明确说明未核实项。

## 资料不全与工具失败的处理链

- 查询结果是字段、依赖或输出的唯一新依据时，先确认资源类型逐字匹配，再看属性路径、必填性、枚举和输出；不要把 API/SDK 参数名直接推断为 ROS 属性层级。
- 查询失败或工具不可用不表示 API 或资源不受支持，也不表示字段不存在；不得据此编造字段值、虚构资源或删除既有资源。
- 此时退回主入口与各专题所记官方来源做离线核对，未确认的字段不写入模板，并如实标注未核实字段与核实局限。
- 不宣称已执行云端查询或校验；工具实际不可用或未调用时如实说明。不能因离线环境无法打开 URL 而删除已核实的官方约束。

## 模板校验方式

- **离线核对**：回读模板确认 JSON 合法后，按本产品核对必填属性（Kv：`Namespace` / `Key` / `Value`；Page：`ContentType` / `PageName`）、`ContentType` 取值在官方枚举内、字面量 `Key` 不超过 512 字符且不含空格或反斜杠（`\`）、`Content` 为合法 Base64，以及每个 `Fn::GetAtt` 的属性在该资源的可用输出属性列表内。通用模板结构与函数核对见 [ROS 模板指南](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- **云端校验（条件适用）**：环境提供 `aliyun_api` 且需要云端模板校验时，调用 ROS `ValidateTemplate`，并用 `TemplateURL` 指向当前工作目录内可读取的本地模板文件，避免把完整模板内容内联为参数：

   ```python
   aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": "<模板文件路径>"})
   ```

   工具不可用时仅做离线校验，并如实说明未执行云端校验。
- 两类校验都不证明命名空间存在性、账号权限、配额、部署结果或运行时健康；部署前按[写入与复用边缘键值记录](knowledge://clouds/aliyun/products/esa/edge-kv-write.md)确认命名空间等外部依赖。

## 容易踩什么坑

- 把工具失败当作“API 或资源不受支持”的结论，或据此删除资源。
- 未核实字段直接写入模板，或把离线摘要的错位描述当作字段取值规则。
- 大模板把内容直接作为参数传递，而不通过 `TemplateURL` 传本地文件路径。
- 工具未调用或不可用时宣称已做云端校验。
