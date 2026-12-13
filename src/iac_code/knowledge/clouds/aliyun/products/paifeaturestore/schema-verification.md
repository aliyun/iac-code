# 核实 Datasource 字段与校验模板

## 何时采用

需要确认 `ALIYUN::PaiFeatureStore::Datasource` 的必填项、枚举、长度或返回属性，或要写入离线材料未覆盖的细节（`Config` 内部键值、各类型 `Uri` 格式、上游实例与工作空间的 ROS 资源类型）时，先按本页核实再写模板。流程可复用于其他 ROS 产品，替换目标资源类型即可。

## 查询顺序与工具区分

1. 先用[主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)与[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)中已核实的结论；字段定义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)为准。
2. 权威 schema 查询：ROS `GetResourceType`，`ResourceType` 传 `ALIYUN::PaiFeatureStore::Datasource`（会话提供 `aliyun_api` 时经其调用）。ROS 的模板、资源类型、模块是全局资源，任意地域查询结果相同，查一个地域即可，不要遍历地域列表。
3. 区分元数据工具：`aliyun_api_doc` 查 `GetResourceType` 时只返回该 API 自身的入参/响应契约，不接受 `ResourceType` 入参，不能替代上面的资源 schema 查询。
4. 官方文档细节（如 `Config` 键值、各类型 `Uri` 格式）：用 `aliyun_doc_search`（ROS 传 `category_id=28850`），摘要不够再获取完整官方文档。
5. 离线兜底：iac_code 自带的离线官方资源索引 `iac_code/tools/cloud/aliyun/ros_validation/data/ros_official_resource_index.json` 含本资源条目与官方文档 URL，元数据接口不可用时可作离线核实来源。

## 工具可用性判断

- 以当前会话实际提供的工具列表为准；技能或文档提及的工具名（如 `aliyun_api`、`ros_validate_template`、`web_fetch`）不代表当前环境可用。工具未提供时不调用，改用已核实的离线知识，并在交付中说明未确认项与未执行的云端校验。
- 工具已提供但出现临时故障（如 DNS 解析失败、元数据暂时不可用）时，不据此认定该 API 不受支持；改用离线来源并如实说明未确认项。

## 校验层级

- 云端语法校验：ROS `ValidateTemplate`（`TemplateURL` 传工作目录内的本地模板路径），或环境提供的专用工具 `ros_validate_template`（入参 `template_url`）。二者均支持当前工作目录内的本地文件路径并自动读取内容，避免把大模板正文直接作为参数传递；核对资源类型、必填属性与枚举取值。
- 云端校验不可用时，用 Python 的 `json` 模块等做离线结构校验：模板可解析、资源与参数及输出集合符合要求、必填属性齐全、枚举与长度合规、`Ref` 与 `Fn::GetAtt` 的目标与属性名合法、条件输出与被引用资源使用同一 `Condition`。
- 离线校验通过不等于云端语法校验通过，更不代表部署或运行时健康已验证；交付中如实说明完成的校验层级。
- 经查官方文档与 schema 仍无法确认的字段，在交付中说明未确认，不臆造字段或云端结果。
