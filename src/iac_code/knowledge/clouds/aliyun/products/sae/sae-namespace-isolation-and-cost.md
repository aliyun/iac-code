# SAE 开发测试多环境规划：隔离与成本分开决策

开发、测试和生产环境先按[按隔离需求选择 SAE 命名空间隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)确定命名空间与 VPC，再通过批量启停应用减少闲置计算费用。

## 隔离边界与闲置费用

- **闲置浪费来自长期保有的应用实例**，不是来自命名空间的划分方式；SAE 自动伸缩实例、按实际用量计费（[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)）。
- **官方降本路径**：SAE 提供逻辑隔离运行环境，并通过「一键启停开发测试环境」能力有效节省硬件成本；计费支持试用额度、按量计费与资源包（预付费），计费详情以官方《计费概述》为准（同上来源，入口见该页「产品计费」部分）。
- **命名空间只提供逻辑隔离**，从服务调用与分布式配置推送视角隔离环境，不是网络隔离边界（[基本概念](https://help.aliyun.com/zh/sae/product-overview/terms)）。划分或合并命名空间本身不会停掉实例，也不会消除闲置费用。

## 多环境规划

1. **先定隔离布局**：按服务调用与配置隔离需求确定沿用默认还是新建自定义命名空间，以及 VPC 与地域组合，判断顺序与组合映射见[按隔离需求选择 SAE 命名空间隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)。隔离是硬约束：需要隔离的环境不能为降本合并进同一命名空间或默认命名空间；网络层隔离也不能靠增减命名空间数量满足，官方多环境方案同样要求为各环境命名空间分别关联不同 VPC（[通过命名空间隔离开发/测试/生产环境](https://help.aliyun.com/zh/sae/configure-namespaces-to-isolate-development-environment-test-environment-and-production-environment)）。
2. **再在既定布局内治理闲置成本**：把测试环境闲置成本交给官方「一键启停开发测试环境」能力与按量计费、资源包等计费模式处理，而不是回头改隔离划分。启停与计费治理的是闲置实例费用；划分或合并命名空间本身不停实例、不改变闲置费用。
3. **两个维度分别判断、不互相替代**：隔离布局不消除闲置成本；启停与计费模式也不提供服务调用、配置推送或网络隔离——停了测试环境不等于生产与测试已隔离。任一维度变更后分别复核另一维度，不把两者合并成一个「省钱」或「隔离」结论。

## 批量启停应用

- **作用对象是应用，命名空间是批量选择范围**：官方多环境方案写明「可以批量启停开发、测试或生产环境中的应用」（[通过命名空间隔离开发/测试/生产环境](https://help.aliyun.com/zh/sae/configure-namespaces-to-isolate-development-environment-test-environment-and-production-environment)）；官方概览把该能力描述为「定时批量启停同一命名空间内的应用，例如定时启停开发环境或测试环境的全部应用」（[核心技术优势与业务价值](https://help.aliyun.com/zh/sae/product-overview/benefits)）。命名空间是环境的划分与批量选择单位，本身不是被启停的实体，不存在「命名空间级电源开关」。
- **已核实的操作入口**：手动批量启停在应用列表选择目标命名空间、勾选其中应用后执行批量启动/停止（[对应用进行批量操作](https://help.aliyun.com/zh/sae/batch-operations-on-applications)）；定时启停在目标命名空间下创建定时启停规则，触发动作为批量启动/停止本命名空间下选中的应用，可选启停全部应用（执行前自动扫描最新应用列表）或部分应用（[创建定时启停规则](https://help.aliyun.com/zh/sae/create-timed-start-stop-rules)）。对运行中应用的具体影响、所需权限与完整步骤仍按这两篇官方操作文档核实后再落地，不臆造额外开关或步骤。
- 官方定时启停文档写明「处于停止状态的应用不产生计算资源的费用」（[创建定时启停规则](https://help.aliyun.com/zh/sae/create-timed-start-stop-rules)），这是启停节省成本的机制；仅指计算资源费用，不假设「停机即完全免费」，也不臆造具体费用、单价或节省比例。按量计费按实际用量计费，计费项与资源包抵扣规则以官方《计费概述》为准（入口见[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)的「产品计费」部分）。

## ROS 资源范围

- `ALIYUN::SAE::Namespace` 负责新建命名空间标识，属性只有 `NamespaceId`、`NamespaceName`、`NamespaceDescription`（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422)）；`DATASOURCE::SAE::Namespace` 只读已有命名空间详情（[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)）。两类资源的属性与输出都没有启停开关或计费模式字段，启停与计费选择是产品侧运行操作，不要在模板里臆造对应属性。
- 隔离结论决定资源声明：需要栈管理的新环境用 `ALIYUN::SAE::Namespace`（见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)）；沿用默认或已有命名空间、只读信息用 `DATASOURCE::SAE::Namespace`（见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)）。多环境模板中各环境的命名空间资源独立声明，成本治理不改变这些选择。
- 启停是运行期操作，与命名空间的创建、删除、替换是不同动作：不要把「测试环境已停止」当作命名空间可删除的依据。占用与发布状态判读见[SAE 命名空间常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)；删除、替换与既有资源保护见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。
