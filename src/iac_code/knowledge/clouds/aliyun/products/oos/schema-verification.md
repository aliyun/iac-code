# 核对 OOS 资源的官方 schema

返回[OOS 产品入口](knowledge://clouds/aliyun/products/oos/oos.md)。本专题给出 `ALIYUN::OOS::Template` 与 `DATASOURCE::OOS::Template` 字段约束的补查方法；具体字段判断见[创建专题](knowledge://clouds/aliyun/products/oos/create-template.md)与[查询专题](knowledge://clouds/aliyun/products/oos/query-template.md)。

## 何时采用

- 本库未覆盖某字段，或离线摘录被截断（例如描述、允许值只给出一部分）。
- 必填性、是否允许更新、长度与允许值约束、默认值（如 `IgnoreExisting`）、返回值的类型与嵌套结构（如数据源返回值 `Tags`）需要确认。
- 涉及版本差异，或创建/查询报错怀疑与字段约束有关。

## 补查顺序与具体参数

1. **先用本库已确认约束**：产品入口与创建、查询专题中已核实的字段判断可直接使用，无需为这些字段再联网复核；ROS 模板通用规范（函数、条件、`Outputs`、`DependsOn`）见 [ROS 官方文档](https://help.aliyun.com/zh/ros/)。
2. **官方 schema 优先**：用 `aliyun_api_doc`，product 取 `ros`，action 取 `GetResourceType`，查询目标资源类型（`ALIYUN::OOS::Template`、`DATASOURCE::OOS::Template`）的定义，读取必填标记、允许更新标记、`Length` / `AllowedValues` 等约束与可用输出属性列表；其余请求参数以该 API 的官方文档为准。
3. **定位文档**：用 `aliyun_doc_search` 在 ROS 类目 `category_id=28850` 内检索，用资源类型名或字段名缩小结果，找到对应的资源定义页或操作文档。
4. **取完整原文**：help.aliyun.com 文档页 URL 追加 `.md` 可取完整 Markdown 原文，例如 `https://help.aliyun.com/zh/ros/developer-reference/aliyun-oos-template.md`。网页渲染的属性表可能丢行或错标必填与允许更新，与 schema 冲突时以 `.md` 原文或 `GetResourceType` 为准。
5. **仍无法确认**：在交付说明中把该字段显式标注「待官方 schema 确认」，并给出查询入口，不在正文推断缺失细节。

资源定义：[ALIYUN::OOS::Template](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oos-template)、[DATASOURCE::OOS::Template](https://help.aliyun.com/zh/ros/developer-reference/datasource-oos-template)；模板正文语法与产品能力见 [OOS 产品文档](https://help.aliyun.com/zh/oos/)。

## 临时故障与重试

- `aliyun_api_doc` 返回「temporarily unavailable」时，稍候对同一调用重试一次；仍失败则按临时故障报告，改用本库离线知识继续，不得据此认定该 API 不受支持、该字段不存在或产品不支持该能力。
- `aliyun_doc_search` 或直接抓取 help.aliyun.com 文档页（含 `.md` 原文）出现名称解析失败（`Temporary failure in name resolution`）、连接超时或网络不可达等网络错误，同属环境级临时故障：同一请求最多重试一次；仍失败则改用本库离线已核实知识与上方官方来源链接继续，不要反复抓取，也不得据此判定文档或字段不存在、产品不支持该能力。
- 临时故障不降低正确性要求：未能确认的字段显式标注「待官方 schema 确认」，不得凭字段名或 API/SDK 参数猜测 ROS 属性层级与约束。

## 易错边界

- 不凭字段名或 API/SDK 参数名推断 ROS 属性层级与嵌套关系；写明字段所属资源与完整属性路径，区分 `Properties`、配置对象与列表项。
- 不凭返回值反推同名输入属性，输入与输出属性集分别以官方属性表和返回值列表为准。
- 摘录或样例只给出部分取值时，只能作为常见示例，完整枚举与校验范围以官方定义为准。
- schema 核对只确认字段定义，不代表云端库存、权限、部署或运行时健康已验证。
