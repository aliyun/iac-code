# 字段核验与工具选择（APIG 服务资源）

返回产品入口：[云原生API网关（APIG）](knowledge://clouds/aliyun/products/apig/apig.md)。本页说明 APIG 服务资源与数据源的字段查证顺序、可用工具的选择与调用方式、网络或元数据故障时的处理，以及模板校验的云端调用与离线降级。适用于 `ALIYUN::APIG::Service` 与 `DATASOURCE::APIG::Service`；属性条件与输出清单见[在网关下创建服务](knowledge://clouds/aliyun/products/apig/create-service.md)与[查询与引用已有服务](knowledge://clouds/aliyun/products/apig/query-service.md)。

## 查证顺序

1. 先读产品入口做选型，再按需读上述专题获取来源条件、输出清单与引用写法。
2. 任务必需但专题未覆盖或注明截断的字段，查官方 schema：GetResourceType 属性摘要（`ResourceType` 传 `ALIYUN::APIG::Service` 或 `DATASOURCE::APIG::Service`）或官方资源文档。
3. 仍无法确认时，在交付说明中标注未核实，不引入猜测的参数值、产品范围或部署结论，也不据此放弃必填项核对。

## 工具选择与调用参数

- 当前工具列表提供 `aliyun_api` 时，用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})` 取属性摘要。
- 只提供 `aliyun_api_doc` 等元数据接口时，改用实际可用的工具，不要调用不存在的工具。
- 官方文档搜索用 `aliyun_doc_search`，ROS 传 `category_id=28850`。
- 官方资源文档可直接核对：[ALIYUN::APIG::Service](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service)、[DATASOURCE::APIG::Service](https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service)。

## 故障处理与重试边界

- 文档搜索（如 `aliyun_doc_search`）出现 DNS 解析失败等网络错误属环境问题：不要反复重试同一搜索，改用入口与专题的离线官方知识及实际可用的元数据接口（如 `aliyun_api_doc`）。
- API 元数据接口（如 GetResourceType）提示临时不可用时，按错误提示短暂等待后对同一调用重试一次；仍失败则如实报告临时故障并把相关字段标注为未核实，不得据此认定接口或资源不受支持。

## 待核实字段与查询入口

离线摘要未覆盖或描述截断的字段，使用前查目标官方 schema（GetResourceType 或上述官方资源文档），无法确认时在交付中明确说明：

- `Addresses` 列表项内部结构；`AiServiceConfig` 内部字段（仅 `SourceType=AI` 适用）。
- `Namespace` 在 `MSE_NACOS` 下的完整语义；`Qualifier` 适用的来源类型。
- `RefreshOptions` 的 `Always` 完整语义与默认值。
- `FC3`、`SAE_K8S_SERVICE`、`AGENT` 来源的专属条件必填项。
- 网关实例本身及其他 APIG 资源类型未在离线材料中核实，同栈创建网关前先查官方文档或 GetResourceType。

## 模板校验与离线降级

- 提供 `aliyun_api` 的环境可用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})`；`TemplateURL` 支持当前工作目录内的本地文件路径，避免把大模板内容直接作为参数传递。
- 当前环境无云端 API 工具时，完成离线 JSON 与结构校验（资源类型名逐字正确、必填与条件必填齐全、枚举值在 AllowedValues 内、`Addresses` 长度不超过 10、引用目标已声明、`Fn::GetAtt` 属性名在对应类型输出清单内、带 `Condition` 的资源与引用其属性的 `Outputs` 条件一致），云端校验交由宿主环境执行；离线校验不代表库存、权限、部署或运行时健康已验证。
- 通用命名、引用与模板规范见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数元数据规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
